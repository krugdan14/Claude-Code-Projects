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
import os
import pathlib
import tempfile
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
# Inside a Databricks job the script signs in as the job and caches downloads in a temp folder.
IN_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ
CACHE = (pathlib.Path(tempfile.gettempdir()) / "nflverse-cache" if IN_DATABRICKS
         else pathlib.Path(__file__).resolve().parent / ".cache")  # noqa: local runs only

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
    "injuries": (
        "injuries",
        [f"injuries_{y}.parquet" for y in PBP_YEARS],
        "Weekly official injury reports: practice status and game status (Out, Doubtful, Questionable).",
    ),
    "depth_charts": (
        "depth_charts",
        [f"depth_charts_{THIS_SEASON}.parquet"],  # the file format changed in 2025; current season only
        "Current-season team depth charts by position (who starts, who backs up).",
    ),
    "snap_counts": (
        "snap_counts",
        [f"snap_counts_{y}.parquet" for y in PBP_YEARS],
        "Offensive, defensive and special-teams snaps and snap share per player per game.",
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


def run_sql(w: WorkspaceClient, warehouse_id: str, sql: str) -> list[list]:
    resp = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id, statement=sql, wait_timeout="50s"
    )
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        resp = w.statement_execution.get_statement(resp.statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"SQL failed: {resp.status.error.message if resp.status.error else resp.status}\n{sql}")
    return (resp.result.data_array if resp.result else None) or []


def rescued_select(w: WorkspaceClient, warehouse_id: str, table: str) -> str:
    """Some nflverse columns change type between seasons (e.g. season INT vs DOUBLE). read_files
    then leaves those rows NULL and parks the value in _rescued_data. Return a SELECT list that
    folds such values back into their columns (and drops _rescued_data)."""
    fq = f"{CATALOG}.{SCHEMA}.{table}"
    keys = {r[0] for r in run_sql(w, warehouse_id, f"""
        SELECT DISTINCT k FROM (SELECT explode(json_object_keys(_rescued_data)) AS k
                                FROM {fq} WHERE _rescued_data IS NOT NULL)
        WHERE k <> '_file_path'""")}
    cols = run_sql(w, warehouse_id, f"""
        SELECT column_name, full_data_type FROM {CATALOG}.information_schema.columns
        WHERE table_schema = '{SCHEMA}' AND table_name = '{table}' ORDER BY ordinal_position""")
    folded = [c for c, _ in cols if c in keys]
    if folded:
        print(f"    folded mismatched types back into: {', '.join(folded)}")
    return ", ".join(
        f"COALESCE(`{c}`, TRY_CAST(get_json_object(_rescued_data, '$.{c}') AS {t})) AS `{c}`"
        if c in keys else f"`{c}`"
        for c, t in cols if c != "_rescued_data")


def build_table(w: WorkspaceClient, warehouse_id: str, table: str, vol_dir: str, comment: str) -> None:
    """Build in a staging table, then swap it in with one atomic CREATE OR REPLACE, so the app
    never sees a half-built table during the daily refresh."""
    staging = f"{table}__staging"
    fq, fq_staging = f"{CATALOG}.{SCHEMA}.{table}", f"{CATALOG}.{SCHEMA}.{staging}"
    run_sql(w, warehouse_id, f"""
        CREATE OR REPLACE TABLE {fq_staging}
        AS SELECT * FROM read_files('{vol_dir}/', format => 'parquet', mergeSchema => true)""")
    select = rescued_select(w, warehouse_id, staging)
    run_sql(w, warehouse_id, f"""
        CREATE OR REPLACE TABLE {fq} COMMENT '{comment.replace("'", "")}'
        AS SELECT {select} FROM {fq_staging}""")
    run_sql(w, warehouse_id, f"DROP TABLE IF EXISTS {fq_staging}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--only", nargs="*", help="table names to load")
    p.add_argument("--skip-download", action="store_true")
    p.add_argument("--views-only", action="store_true", help="only rebuild the views")
    p.add_argument("--views-sql", default=None,
                   help="path to views.sql (default: next to this script)")
    p.add_argument("--refresh", action="store_true",
                   help="re-download and re-upload the current season's files")
    args, _ = p.parse_known_args()  # a Databricks job may pass extra arguments

    w = WorkspaceClient() if IN_DATABRICKS else WorkspaceClient(profile=PROFILE)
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
        build_table(w, warehouse_id, table, vol_dir, comment)
        print(f"    table {CATALOG}.{SCHEMA}.{table} ready")

    create_views(w, warehouse_id, args.views_sql)


def script_dir() -> pathlib.Path:
    try:
        return pathlib.Path(__file__).resolve().parent
    except NameError:  # Databricks runs job scripts via exec(), without __file__
        return pathlib.Path(sys.argv[0]).resolve().parent


def create_views(w: WorkspaceClient, warehouse_id: str, views_sql: str | None = None) -> None:
    sql = pathlib.Path(views_sql or script_dir() / "views.sql").read_text()
    for stmt in sql.split(";;"):
        if stmt.strip():
            run_sql(w, warehouse_id, stmt.format(s=f"{CATALOG}.{SCHEMA}"))
            name = stmt.split("VIEW", 1)[1].split()[0]
            print(f"view {name.format(s=f'{CATALOG}.{SCHEMA}')} ready")


if __name__ == "__main__":
    main()
