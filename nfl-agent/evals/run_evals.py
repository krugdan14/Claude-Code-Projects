"""Run the NFL agent against the eval cases and grade the answers.

Usage (from the repo root, with ~/.local/bin on PATH):
    .venv/bin/python nfl-agent/evals/run_evals.py
    .venv/bin/python nfl-agent/evals/run_evals.py --model databricks-gpt-oss-120b
    .venv/bin/python nfl-agent/evals/run_evals.py --only lions_4th_down_2025 sb_2020_result --repeat 3

Writes a markdown report and a JSON transcript to nfl-agent/evals/results/.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import sys
import time
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
_pre = argparse.ArgumentParser(add_help=False)
_pre.add_argument("--app-dir", default=str(HERE.parent / "app"),
                  help="folder holding agent.py, e.g. an older version to compare against")
APP_DIR = _pre.parse_known_args()[0].app_dir
sys.path.insert(0, APP_DIR)
sys.path.insert(0, str(HERE))

from databricks.sdk import WorkspaceClient  # noqa: E402

import agent as agent_mod  # noqa: E402
from agent import LLM_ENDPOINT, NFLAgent  # noqa: E402
from cases import CASES, S  # noqa: E402

DECLINE_WORDS = ("does not", "doesn't", "do not", "don't", "not available", "cannot", "can't",
                 "unable", "no information", "not include", "not cover", "isn't", "is not")


def _display_path(path: str) -> str:
    """Path relative to the repo when possible, so reports never contain a home folder."""
    p = pathlib.Path(path).resolve()
    try:
        return str(p.relative_to(HERE.parent.parent))
    except ValueError:
        return p.name


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("‑", "-").replace("–", "-").replace("—", "-")
    return text.lower()


def numbers_in(text: str) -> list[float]:
    return [float(x.replace(",", "").rstrip(".")) for x in re.findall(r"\d[\d,]*\.?\d*", text)]


def strip_name(s: str) -> str:
    return re.sub(r"[^a-z]", "", norm(s))  # letters only: "De ’Von" == "DeVon"


def check_value(col: str, val: str | None, answer: str, team_names: dict[str, list[str]]) -> bool:
    if val is None:
        return True
    a = norm(answer)
    if col.startswith("team"):
        return any(re.search(rf"\b{re.escape(n.lower())}\b", a) for n in team_names.get(val, [val]))
    if col.startswith("name"):
        return strip_name(val) in strip_name(answer)
    e = float(val)
    for x in numbers_in(a):
        if e == int(e) and abs(e) >= 1:
            if x == abs(e):
                return True
        elif abs(x - abs(e)) <= max(0.051, 0.005 * abs(e)) or (x == int(x) and x == round(abs(e))):
            return True
    return False


def team_context(answer: str, names: list[str]) -> str:
    """The lines that mention any of a team's names, each with the two lines after it."""
    lines = norm(answer).splitlines()
    keep = set()
    for i, line in enumerate(lines):
        if any(re.search(rf"\b{re.escape(n.lower())}\b", line) for n in names):
            keep.update(range(i, min(i + 3, len(lines))))
    return "\n".join(lines[i] for i in sorted(keep))


def golden_rows(w: WorkspaceClient, wh: str, sql: str) -> tuple[list[str], list[list]]:
    r = w.statement_execution.execute_statement(warehouse_id=wh, statement=sql, wait_timeout="50s")
    if not r.result:
        raise RuntimeError(f"golden query failed: {r.status}")
    cols = [c.name for c in r.manifest.schema.columns]
    return cols, (r.result.data_array or [])[:5]


def run_case(agent: NFLAgent, case: dict, expected, team_names) -> dict:
    t0 = time.time()
    steps, answer, errors = [], "", 0
    for ev in agent.chat([{"role": "user", "content": case["q"]}]):
        if ev.kind == "tool_call":
            steps.append({"tool": ev.text, "sql": ev.detail})
        elif ev.kind == "tool_result":
            steps[-1]["result"] = ev.detail[:600]
            errors += ev.detail.startswith(("SQL error", "Error"))
        else:
            answer = ev.text
    secs = round(time.time() - t0, 1)
    return grade(case, expected, team_names, answer, steps, errors, secs)


def grade(case, expected, team_names, answer, steps, errors, secs) -> dict:
    misses = []
    if case.get("kind") == "declines":
        ok = any(wd in norm(answer) for wd in DECLINE_WORDS)
        if not ok:
            misses.append("did not decline")
    else:
        cols, rows = expected
        multi_team = len(rows) > 1 and cols and cols[0].startswith("team")
        for row in rows:
            # With one row per team, each team's numbers must appear near that team's name
            # (same line or the two after), so the right numbers for the wrong team don't pass.
            names = team_names.get(row[0]) or next((v for v in team_names.values() if row[0] in v), [row[0]])
            text = team_context(answer, names) if multi_team else answer
            for col, val in zip(cols, row):
                if not col.startswith("_") and not check_value(col, val, text, team_names):
                    misses.append(f"{col}={val}" + (f" (near {row[0]})" if multi_team else ""))
        ok = not misses
    return dict(id=case["id"], tier=case["tier"], q=case["q"], ok=ok, misses=misses,
                answer=answer, queries=len(steps), sql_errors=errors, seconds=secs, steps=steps)


def main() -> None:
    ap = argparse.ArgumentParser(parents=[_pre])
    ap.add_argument("--label", default="", help="added to the report file name")
    ap.add_argument("--model", default=LLM_ENDPOINT)
    ap.add_argument("--profile", default="nfl")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--repeat", type=int, default=1, help="run each case N times")
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()

    w = WorkspaceClient(profile=args.profile)
    try:
        agent = NFLAgent(w, llm_endpoint=args.model)
    except TypeError:  # older agent.py without the llm_endpoint option
        agent_mod.LLM_ENDPOINT = args.model
        agent = NFLAgent(w)
    wh = agent.warehouse_id
    cases = [c for c in CASES if not args.only or c["id"] in args.only]

    r = w.statement_execution.execute_statement(
        warehouse_id=wh, wait_timeout="50s",
        statement=f"SELECT team_abbr, team_name, team_nick FROM {S}.teams")
    team_names = {a: [a, n, k] for a, n, k in r.result.data_array}

    print(f"Model {args.model}: computing {len(cases)} golden answers…")
    expected = {}
    for c in cases:
        if c.get("kind") != "declines":
            expected[c["id"]] = golden_rows(w, wh, c["golden"])

    jobs = [c for c in cases for _ in range(args.repeat)]
    results = []
    with cf.ThreadPoolExecutor(args.concurrency) as ex:
        futs = {ex.submit(run_case, agent, c, expected.get(c["id"]), team_names): c for c in jobs}
        for f in cf.as_completed(futs):
            res = f.result()
            results.append(res)
            print(f"  {'PASS' if res['ok'] else 'FAIL'}  {res['id']}  ({res['seconds']}s)"
                  + ("" if res["ok"] else f"  missing {', '.join(res['misses'])}"), flush=True)

    order = {c["id"]: i for i, c in enumerate(CASES)}
    results.sort(key=lambda r: order[r["id"]])
    passed = sum(r["ok"] for r in results)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    base = out / f"{stamp}-{args.model}{'-' + args.label if args.label else ''}"
    base.with_suffix(".json").write_text(json.dumps(
        dict(model=args.model, expected={k: v for k, v in expected.items()}, results=results), indent=1))

    lines = [f"# Eval: {args.model} {args.label} ({stamp})", "", f"Agent code: `{_display_path(APP_DIR)}`", "",
             f"**{passed}/{len(results)} passed**", "", "| Tier | Pass rate |", "|---|---|"]
    for t in sorted({r["tier"] for r in results}):
        tr = [r for r in results if r["tier"] == t]
        lines.append(f"| {t} | {sum(r['ok'] for r in tr)}/{len(tr)} |")
    lines += ["", f"Median time {sorted(r['seconds'] for r in results)[len(results)//2]}s · "
              f"{sum(r['queries'] for r in results)} queries · {sum(r['sql_errors'] for r in results)} SQL errors",
              "", "| Case | Result | Missing | Answer |", "|---|---|---|---|"]
    for r in results:
        ans = r["answer"].replace("\n", " ").replace("|", "/")[:220]
        lines.append(f"| {r['id']} | {'✅' if r['ok'] else '❌'} | {', '.join(r['misses'])} | {ans} |")
    base.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print(f"\n{passed}/{len(results)} passed → {base.with_suffix('.md')}")


if __name__ == "__main__":
    main()
