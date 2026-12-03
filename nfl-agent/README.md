# NFL Stats Chat (Databricks)

A chat app where you ask NFL questions in plain English. An LLM served by Databricks
(`databricks-gpt-oss-120b`) answers by writing read-only SQL against
[nflverse](https://github.com/nflverse) data stored as Delta tables in `workspace.nfl`.

Model choice (December 2026 evals, 30 questions run twice): gpt-oss-120b 58/60,
Llama 3.3 70B 55/60. Both are free on Free Edition; gpt-oss uses more of the daily quota.

Free Edition notes: the app stops 24 hours after each start or redeploy (restart it from
the Apps page), going over the daily quota shuts down workspace compute for the rest of the
day, and the workspace is for non-commercial use only.

## Setup

1. Install the [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) and sign in
   to your workspace under a profile named `nfl`:
   `databricks auth login --host <your-workspace-url> --profile nfl`
2. Create a Python virtual environment at the repo root and install `databricks-sdk` and `requests`.
3. Load the data: `.venv/bin/python nfl-agent/data/load_nflverse.py`
4. Create a Databricks App named `nfl-stats-chat` with two resources: your SQL warehouse
   (key `sql-warehouse`, `CAN_USE`) and the model endpoint (key `llm`, `CAN_QUERY`). Grant its
   service principal `USE CATALOG` on `workspace` and `USE SCHEMA, SELECT` on `workspace.nfl`.
   Then deploy `nfl-agent/app` with the redeploy commands below. The app's URL is on its page
   under **Compute → Apps**.

## Layout

| Path | What it is |
|---|---|
| `data/load_nflverse.py` | Downloads nflverse parquet files, uploads to volume `workspace.nfl.raw`, builds the tables, then the views in `views.sql` |
| `data/views.sql` | Curated views that build football definitions into the data (`plays`, `player_seasons`, `qb_starts`, `team_records`) |
| `app/agent.py` | The agent: tool-calling loop with `run_sql` and `describe_table` tools |
| `app/schema_notes.py` | Table guide and football glossary given to the model in its system prompt. Edit this to improve answers |
| `app/app.py` | Streamlit chat UI |
| `app/app.yaml` | Databricks App config (model endpoint and schema env vars) |
| `app/ask.py` | Ask one question from your terminal, without the app |
| `evals/cases.py` | Test questions, each with a reference SQL query that computes the right answer |
| `evals/run_evals.py` | Runs the agent on every test question, grades the answers, writes a report to `evals/results/` |

## Data (`workspace.nfl`)

Tables: `games`, `player_week_stats`, `player_season_stats`, `player_postseason_stats`,
`team_week_stats`, `team_season_stats`, `rosters`, `players` and `teams` cover 1999 to now.
`play_by_play` covers 2016 to now.

Views, which the agent is told to use first:

| View | What it builds in |
|---|---|
| `player_seasons` | One row per player per season, with draft year/round, undrafted, rookie season, age |
| `team_records` | Wins, losses and points per team per season, regular season or playoffs |
| `qb_starts` | One row per starting QB per game, with the result: for "record as a starter" questions |
| `plays` | Play-by-play with flags such as `went_for_it`, `is_dropback`, `in_red_zone`, `is_competitive`, and full player names |

When the agent gets a football term wrong, add a flag or column to a view in `data/views.sql`
(then run the loader with `--views-only`), or a line to the glossary in `app/schema_notes.py`.
Then add a test case.

## Common tasks

The CLI is installed at `~/.local/bin/databricks`. Put it on your PATH first:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Refresh the current season's data (run it weekly during the season):

```bash
.venv/bin/python nfl-agent/data/load_nflverse.py --refresh
```

Ask a question from the terminal:

```bash
cd nfl-agent/app && ../../.venv/bin/python ask.py "Who has the most receiving TDs this season?"
```

Run the tests (about 5 minutes; use `--model` to try another endpoint, `--only <id>` for single cases):

```bash
.venv/bin/python nfl-agent/evals/run_evals.py
```

Redeploy the app after changing code in `app/`:

```bash
SRC=/Workspace/Users/$(databricks -p nfl current-user me -o json | python3 -c 'import json,sys;print(json.load(sys.stdin)["userName"])')/nfl-stats-chat
for f in app.py agent.py schema_notes.py app.yaml requirements.txt; do databricks -p nfl workspace import "$SRC/$f" --file nfl-agent/app/$f --format AUTO --overwrite; done
databricks -p nfl apps deploy nfl-stats-chat --source-code-path "$SRC"
```

To switch models, change `LLM_ENDPOINT` in `app/app.yaml`. Also add the new endpoint as an
app resource with `CAN_QUERY` permission, either in the app's settings in Databricks or with
`databricks apps update`.

## Security

The app runs as its own service principal. That principal has `SELECT` on `workspace.nfl`,
`CAN_USE` on the SQL warehouse and `CAN_QUERY` on the model endpoint, and nothing else.
The agent also rejects any query that isn't a single `SELECT`/`WITH` statement.
