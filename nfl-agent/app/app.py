"""Streamlit chat UI for the NFL stats agent (runs as a Databricks App)."""

import logging
import traceback

import streamlit as st

from agent import LLM_ENDPOINT, NFLAgent

st.set_page_config(page_title="NFL Stats Chat", page_icon="🏈", layout="centered")

EXAMPLES = [
    "Who led the NFL in passing yards this season?",
    "How did the Chiefs do in the playoffs over the last 5 seasons?",
    "Compare Derrick Henry and Saquon Barkley's 2024 rushing stats",
    "Which teams have the best record at home since 2020?",
]


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("nfl_app")


@st.cache_resource
def get_agent() -> NFLAgent:
    return NFLAgent()


with st.sidebar:
    st.header("🏈 NFL Stats Chat")
    st.caption(
        "Ask about players, teams, games and play-by-play from 1999 to today. "
        "Answers come from nflverse data in Databricks."
    )
    st.caption(f"Model: `{LLM_ENDPOINT}`")
    show_work = st.toggle("Show queries", value=False)
    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []


def render_steps(steps):
    if not steps or not show_work:
        return
    with st.expander(f"{len(steps)} quer{'y' if len(steps) == 1 else 'ies'} run"):
        for label, sql, result in steps:
            st.markdown(f"**{label}**")
            if sql:
                st.code(sql, language="sql")
            st.text(result[:2000])


for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        render_steps(m.get("steps"))
        st.markdown(m["content"])

prompt = st.chat_input("Ask about NFL stats…")
if not st.session_state.messages and not prompt:
    st.markdown("#### Try asking")
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 2].button(ex, key=f"ex{i}", use_container_width=True):
            prompt = ex

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    steps, answer = [], ""
    with st.chat_message("assistant"):
        log.info("question: %s", prompt)
        with st.status("Looking that up…", expanded=False) as status:
            pending = None
            try:
                for ev in get_agent().chat(history):
                    if ev.kind == "tool_call":
                        status.update(label=f"{ev.text}…")
                        pending = (ev.text, ev.detail)
                    elif ev.kind == "tool_result" and pending:
                        steps.append((pending[0], pending[1], ev.detail))
                        pending = None
                    elif ev.kind in ("answer", "error"):
                        if ev.kind == "error":
                            log.error("agent error: %s", ev.text)
                        answer = ev.text
                status.update(label=f"Done · {len(steps)} quer{'y' if len(steps) == 1 else 'ies'}",
                              state="complete")
            except Exception as e:  # noqa: BLE001
                log.error("chat failed for %r\n%s", prompt, traceback.format_exc())
                answer = f"Sorry, something went wrong ({type(e).__name__}). Please try again."
                status.update(label="Something went wrong", state="error")
        log.info("answered after %d queries", len(steps))
        render_steps(steps)
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer, "steps": steps})
