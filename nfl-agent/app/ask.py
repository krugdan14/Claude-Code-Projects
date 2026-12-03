"""Local test: .venv/bin/python nfl-agent/app/ask.py "question" (uses the 'nfl' CLI profile)."""
import sys
from databricks.sdk import WorkspaceClient
from agent import NFLAgent

agent = NFLAgent(WorkspaceClient(profile="nfl"))
for ev in agent.chat([{"role": "user", "content": " ".join(sys.argv[1:])}]):
    if ev.kind == "tool_call":
        print(f"-> {ev.text}: {ev.detail}")
    elif ev.kind == "tool_result":
        print("   " + ev.detail[:300].replace("\n", "\n   "))
    else:
        print(f"\n{ev.text}")
