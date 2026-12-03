"""NFL stats agent: an LLM on Databricks Model Serving that answers questions by
running read-only SQL against the workspace.nfl Delta tables."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Iterator

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

from schema_notes import SCHEMA_NOTES

log = logging.getLogger("nfl_agent")

LLM_ENDPOINT = os.getenv("LLM_ENDPOINT", "databricks-gpt-oss-120b")
CATALOG_SCHEMA = os.getenv("NFL_SCHEMA", "workspace.nfl")
MAX_TOOL_ROUNDS = 10
MAX_ROWS = 100
MAX_RESULT_CHARS = 8000

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_sql",
            "description": (
                "Run one read-only Databricks SQL SELECT query against the NFL tables and "
                f"return up to {MAX_ROWS} rows. Always use fully qualified names like "
                f"{CATALOG_SCHEMA}.games."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "A single SELECT or WITH query."}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "describe_table",
            "description": "List every column of one NFL table with its type. Use when the notes "
                           "do not list a column you need.",
            "parameters": {
                "type": "object",
                "properties": {"table": {"type": "string", "description": "Table name, e.g. play_by_play"}},
                "required": ["table"],
            },
        },
    },
]


def system_prompt() -> str:
    today = dt.date.today()
    season = today.year if today.month >= 9 else today.year - 1
    return f"""You are an NFL stats assistant. Today is {today:%A, %B %d, %Y}; the most recent \
NFL season is {season} (a season is labelled by the year it starts, so the Super Bowl played in \
February {season + 1} belongs to season {season}).

Answer questions using ONLY data you retrieve with the run_sql tool from the tables below. \
Never guess or rely on memory for a number, score, or record: if you have not queried it, query it. \
Every number in your answer must appear in, or be computed from, a query result in this \
conversation. If a result looks wrong for the question (for example a career playoff record \
of 120-38), your query is wrong: fix it and run it again. If a query errors, read the error, \
fix the query, and try again. If the data does not cover a \
question (for example news, injuries today, or contracts), say so plainly.

When you answer: lead with the direct answer, then the key supporting numbers. Use a small \
markdown table when comparing several players, teams, or seasons. Mention the season(s) and \
whether figures are regular season, playoffs, or both. Refer to teams by name (Kansas City \
Chiefs), not abbreviation. Format numbers with thousands separators. Do not show SQL unless asked.

{SCHEMA_NOTES.format(s=CATALOG_SCHEMA)}"""


@dataclass
class Event:
    kind: str  # "tool_call" | "tool_result" | "answer" | "error"
    text: str
    detail: str = ""


class NFLAgent:
    def __init__(self, client: WorkspaceClient | None = None, warehouse_id: str | None = None,
                 llm_endpoint: str | None = None):
        self.w = client or WorkspaceClient()
        self.llm_endpoint = llm_endpoint or LLM_ENDPOINT
        self.warehouse_id = warehouse_id or os.getenv("DATABRICKS_WAREHOUSE_ID") \
            or next(iter(self.w.warehouses.list())).id
        self._team_codes: set[str] | None = None

    # ---------- tools ----------
    def run_sql(self, query: str) -> str:
        q = query.strip().rstrip(";").strip()
        if ";" in q:
            return "Error: only one statement is allowed."
        if not re.match(r"(?is)^\s*(select|with)\b", q):
            return "Error: only SELECT/WITH queries are allowed."
        # "Top 1" queries hide ties: fetch the top 5 instead and flag a tie for first.
        top1 = re.search(r"(?is)\border\s+by\b.*\blimit\s+1\s*$", q)
        if top1:
            q = re.sub(r"(?is)\blimit\s+1\s*$", "LIMIT 5", q)
        resp = self.w.statement_execution.execute_statement(
            warehouse_id=self.warehouse_id, statement=q, wait_timeout="50s", row_limit=MAX_ROWS,
        )
        while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
            time.sleep(1)
            resp = self.w.statement_execution.get_statement(resp.statement_id)
        if resp.status.state != StatementState.SUCCEEDED:
            msg = resp.status.error.message if resp.status.error else str(resp.status.state)
            return f"SQL error: {msg[:1500]}"
        cols = [c.name for c in resp.manifest.schema.columns]
        rows = (resp.result.data_array if resp.result else None) or []
        if not rows:
            return "Query returned 0 rows." + self._bad_team_codes(q)
        note = ""
        if top1:
            tied = [r for r in rows if r[-1] == rows[0][-1]]
            if len(tied) > 1:
                note = (f"\nNOTE: {len(tied)} rows TIE for first on {cols[-1]} = {rows[0][-1]}. "
                        "Name all of them in your answer.")
            else:
                rows = rows[:1]
        lines = [" | ".join(cols)] + [" | ".join("" if v is None else str(v) for v in r) for r in rows]
        out = "\n".join(lines) + note
        if len(out) > MAX_RESULT_CHARS:
            out = out[:MAX_RESULT_CHARS] + "\n... (truncated; aggregate or filter more)"
        if resp.manifest.truncated:
            out += f"\n(only first {MAX_ROWS} rows shown)"
        return out

    def _bad_team_codes(self, q: str) -> str:
        """A 0-row result from a wrong team code ('LAR', 'JAC') looks like a real answer. Flag it."""
        # only values compared with a team-like column, so 'REG' or 'QB' are never flagged
        codes = set()
        for m in re.finditer(r"(?i)\b(?:\w*team\w*|opponent|favorite|underdog|winner)\s*"
                             r"(=\s*'[A-Za-z]{2,3}'|in\s*\([^)]*\))", q):
            codes |= {c.upper() for c in re.findall(r"'([A-Za-z]{2,3})'", m.group(1))}
        if not codes:
            return ""
        if self._team_codes is None:
            resp = self.w.statement_execution.execute_statement(
                warehouse_id=self.warehouse_id, wait_timeout="30s",
                statement=f"SELECT DISTINCT home_team FROM {CATALOG_SCHEMA}.games")
            rows = (resp.result.data_array if resp.result else None) or []
            self._team_codes = {r[0] for r in rows}
            if not self._team_codes:
                return ""
        bad = sorted(codes - self._team_codes)
        if not bad:
            return ""
        return (f"\nNOTE: {', '.join(repr(b) for b in bad)} is not a team code in this data, so this "
                f"result is NOT an answer. Valid codes: {', '.join(sorted(self._team_codes))} "
                "(Rams = LA, Chargers = LAC, Jaguars = JAX, Commanders = WAS). Fix the filter and re-run.")

    def describe_table(self, table: str) -> str:
        name = re.sub(r"[^a-z_]", "", table.split(".")[-1].lower())
        catalog, schema = CATALOG_SCHEMA.split(".")
        return self.run_sql(
            f"SELECT column_name, data_type, comment FROM {catalog}.information_schema.columns "
            f"WHERE table_schema = '{schema}' AND table_name = '{name}' "
            "AND column_name <> '_rescued_data' ORDER BY ordinal_position"
        ).replace(f"(only first {MAX_ROWS} rows shown)", "")

    # ---------- LLM loop ----------
    def _complete(self, messages: list[dict], tools: bool = True) -> dict:
        for attempt in range(4):
            try:
                resp = self.w.api_client.do(
                    "POST", f"/serving-endpoints/{self.llm_endpoint}/invocations",
                    body={"messages": messages, **({"tools": TOOLS} if tools else {}),
                          "temperature": 0.1, "max_tokens": 4000},
                )
                break
            except Exception as e:  # noqa: BLE001
                transient = any(s in str(e).lower() for s in
                                ("429", "rate limit", "too many", "503", "temporarily", "timed out"))
                if not transient or attempt == 3:
                    raise
                time.sleep(2 * 2 ** attempt)
        msg = resp["choices"][0]["message"]
        content = msg.get("content")
        if isinstance(content, list):  # some endpoints return [{"type": "text", "text": ...}, ...]
            msg["content"] = "".join(p.get("text", "") for p in content
                                     if isinstance(p, dict) and p.get("type") == "text")
        return msg

    @staticmethod
    def _text_tool_call(content: str | None) -> dict | None:
        """Llama sometimes writes a tool call as JSON text instead of a tool_calls entry."""
        if not content:
            return None
        m = re.search(r"\{.*\}", content, re.S)
        if not m:
            return None
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
        name = obj.get("name") or obj.get("function")
        args = obj.get("parameters") or obj.get("arguments")
        if name in ("run_sql", "describe_table") and isinstance(args, dict):
            return {"id": "text_call", "type": "function",
                    "function": {"name": name, "arguments": json.dumps(args)}}
        return None

    def chat(self, history: list[dict]) -> Iterator[Event]:
        """history: [{"role": "user"|"assistant", "content": str}, ...]"""
        messages = [{"role": "system", "content": system_prompt()}] + history
        nudged = False
        for _ in range(MAX_TOOL_ROUNDS):
            try:
                msg = self._complete(messages)
            except Exception as e:  # noqa: BLE001
                log.exception("model endpoint %s failed", self.llm_endpoint)
                yield Event("error", f"The model endpoint failed: {e}")
                return
            calls = msg.get("tool_calls") or []
            if not calls and (tc := self._text_tool_call(msg.get("content"))):
                calls = [tc]
                msg = {"role": "assistant", "content": None, "tool_calls": calls}
            if not calls:
                if not (msg.get("content") or "").strip() and not nudged:
                    # Reasoning models occasionally stop without writing the answer: ask once more.
                    nudged = True
                    messages.append({"role": "user", "content":
                                     "Please write your final answer to my question now, using the query results above."})
                    continue
                # gpt-oss sometimes leaves citation markers like 【0†L1-L2】 in its text
                text = re.sub(r"\s?【[^】]*】", "", msg.get("content") or "").strip()
                yield Event("answer", text or
                            "Sorry, I couldn't put together an answer. Please try rephrasing the question.")
                return
            messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls})
            for call in calls:
                fn = call["function"]["name"]
                try:
                    args = json.loads(call["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                try:
                    if fn == "run_sql":
                        yield Event("tool_call", "Running SQL", args.get("query", ""))
                        result = self.run_sql(args.get("query", ""))
                    elif fn == "describe_table":
                        yield Event("tool_call", f"Looking up columns of {args.get('table')}", "")
                        result = self.describe_table(args.get("table", ""))
                    else:
                        result = f"Unknown tool {fn}"
                except Exception as e:  # noqa: BLE001  (permission errors, timeouts, network)
                    log.exception("tool %s failed", fn)
                    result = f"Tool error: {type(e).__name__}: {str(e)[:800]}"
                yield Event("tool_result", fn, result)
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
        # Out of query rounds: answer from what the queries found instead of giving up.
        messages.append({"role": "user", "content":
                         "You have used all your queries. Do not call any more tools. Answer my question now "
                         "using only the query results above. If something is missing, say what you could not "
                         "confirm."})
        try:
            msg = self._complete(messages, tools=False)
            text = re.sub(r"\s?【[^】]*】", "", msg.get("content") or "").strip()
        except Exception:  # noqa: BLE001
            log.exception("final answer after query budget failed")
            text = ""
        log.warning("hit the query budget (%d rounds)", MAX_TOOL_ROUNDS)
        yield Event("answer", text or
                    "I couldn't finish that within my query budget. Try asking a narrower question.")
