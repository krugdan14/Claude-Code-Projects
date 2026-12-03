"""Load nflverse open NFL data into Databricks Delta tables.

Downloads parquet files from the nflverse-data GitHub releases, uploads them to
a Unity Catalog volume, then builds one Delta table per dataset with SQL.

Usage:
    .venv/bin/python nfl-agent/data/load_nflverse.py                # everything
    .venv/bin/python nfl-agent/data/load_nflverse.py --only games   # one dataset
    .venv/bin/python nfl-agent/data/load_nflverse.py --skip-download
    .venv/bin/python nfl-agent/data/load_nflverse.py --views-only   # views.sql only

Re-running is safe: files already uploaded are skipped and tables are replaced.
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys
import time

import requests
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = "nfl"
CATALOG = "workspace"
SCHEMA = "nfl"
VOLUME = "raw"
BASE = "https://github.com/nflverse/nflverse-data/releases/download"
CACHE = pathlib.Path(__file__).resolve().parent / ".cache"

THIS_SEASON = dt.date.today().year if dt.date.today().month >= 9 else dt.date.today().year - 1
ALL_YEARS = range(1999, THIS_SEASON + 1)
PBP_YEARS = range(2016, THIS_SEASON + 1)  # play-by-play is ~22 MB/season

# table name -> (release tag, file names, table comment)
DATASETS: dict[str, tuple[str, list[str], str]] = {
    "player_week_stats": (
        "stats_player",
        [f"stats_player_week_{y}.parquet" for y in ALL_YEARS],
        "One row per player per game week (regular season and playoffs), 1999-present.",
    ),
    "player_season_stats": (
        "stats_player",
        [f"stats_player_reg_{y}.parquet" for y in ALL_YEARS],
        "Regular-season totals, one row per player per season, 1999-present.",
    ),
    "player_postseason_stats": (
        "stats_player",
        [f"stats_player_post_{y}.parquet" for y in ALL_YEARS if y < THIS_SEASON],
        "Playoff totals, one row per player per season, 1999-present.",
    ),
    "team_week_stats": (
        "stats_team",
        [f"stats_team_week_{y}.parquet" for y in ALL_YEARS],
        "One row per team per game week, 1999-present.",
    ),
    "team_season_stats": (
        "stats_team",
        [f"stats_team_reg_{y}.parquet" for y in ALL_YEARS],
        "Regular-season totals, one row per team per season, 1999-present.",
    ),
    "games": (
        "schedules",
        ["games.parquet"],
        "Every game with date, teams, final score, betting lines, stadium and weather, 1999-present.",
    ),
    "rosters": (
        "rosters",
        [f"roster_{y}.parquet" for y in ALL_YEARS],
        "Season rosters: player, team, position, jersey, height/weight, college.",
    ),
    "players": (
        "players",
        ["players.parquet"],
        "Player directory with ids, names, birth date, position, draft info.",
    ),
    "teams": (
        "teams",
        ["teams_colors_logos.parquet"],
        "Team abbreviations, full names, conference, division, colors and logos.",
    ),
    "play_by_play": (
        "pbp",
        [f"play_by_play_{y}.parquet" for y in PBP_YEARS],
        f"Every play with EPA/WPA and participants, {PBP_YEARS.start}-present.",
    ),
}


def download(tag: str, name: str, refresh: bool) -> pathlib.Path | None:
    dest = CACHE / tag / name
    if dest.exists() and not refresh:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(f"{BASE}/{tag}/{name}", timeout=120)
    if r.status_code == 404:
        print(f"    (not published yet: {name})")
        return None
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def run_sql(w: WorkspaceClient, warehouse_id: str, sql: str) -> None:
    resp = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id, statement=sql, wait_timeout="50s"
    )
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        resp = w.statement_execution.get_statement(resp.statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"SQL failed: {resp.status.error.message if resp.status.error else resp.status}\n{sql}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--only", nargs="*", help="table names to load")
    p.add_argument("--skip-download", action="store_true")
    p.add_argument("--views-only", action="store_true", help="only rebuild the views")
    p.add_argument("--refresh", action="store_true",
                   help="re-download and re-upload the current season's files")
    args = p.parse_args()

    w = WorkspaceClient(profile=PROFILE)
    warehouse_id = next(iter(w.warehouses.list())).id
    print(f"Warehouse {warehouse_id}")

    run_sql(w, warehouse_id, f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA} "
                             "COMMENT 'NFL data from nflverse (github.com/nflverse)'")
    run_sql(w, warehouse_id, f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.{VOLUME}")

    tables = [] if args.views_only else (args.only or list(DATASETS))
    for table in tables:
        tag, files, comment = DATASETS[table]
        vol_dir = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}/{table}"
        print(f"== {table} ({len(files)} files)")
        if not args.skip_download:
            existing = set()
            try:
                existing = {e.name for e in w.files.list_directory_contents(vol_dir)}
            except Exception:
                pass
            for name in files:
                current = str(THIS_SEASON) in name or "_" not in name.removesuffix(".parquet")
                refresh = args.refresh and (current or len(files) == 1)
                if name in existing and not refresh:
                    continue
                path = download(tag, name, refresh)
                if path is None:
                    continue
                with path.open("rb") as f:
                    w.files.upload(f"{vol_dir}/{name}", f, overwrite=True)
                print(f"    uploaded {name}")
        run_sql(w, warehouse_id, f"""
            CREATE OR REPLACE TABLE {CATALOG}.{SCHEMA}.{table}
            COMMENT '{comment.replace("'", "")}'
            AS SELECT * FROM read_files('{vol_dir}/', format => 'parquet',
                                        mergeSchema => true)
        """)
        print(f"    table {CATALOG}.{SCHEMA}.{table} ready")

    create_views(w, warehouse_id)


def create_views(w: WorkspaceClient, warehouse_id: str) -> None:
    sql = (pathlib.Path(__file__).resolve().parent / "views.sql").read_text()
    for stmt in sql.split(";;"):
        if stmt.strip():
            run_sql(w, warehouse_id, stmt.format(s=f"{CATALOG}.{SCHEMA}"))
            name = stmt.split("VIEW", 1)[1].split()[0]
            print(f"view {name.format(s=f'{CATALOG}.{SCHEMA}')} ready")


if __name__ == "__main__":
    sys.exit(main())
