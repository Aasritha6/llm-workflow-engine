"""LLM Workflow Engine dashboard. Runs the engine itself, so it needs no API server.

    streamlit run ui/dashboard.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_workflow_engine import limits, llm  # noqa: E402
from llm_workflow_engine.templates import TEMPLATES  # noqa: E402
from llm_workflow_engine.workflow import WorkflowError  # noqa: E402
from llm_workflow_engine.workspace import RunIn, Workspace, build_steps, most_model_calls  # noqa: E402
from ui.own_key import own_keys  # noqa: E402

load_dotenv(".env")
MAX_STEPS = 6
MAX_TASK_CHARS = 500
MAX_DOCUMENT_CHARS = 100_000
STATUS_COLOR = {"pending": "#f1f5f9", "running": "#fef08a", "done": "#dcfce7", "needs_review": "#fed7aa", "failed": "#fecaca", "skipped": "#e2e8f0"}

st.set_page_config(page_title="LLM Workflow Engine", layout="wide")
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; }
      [data-testid="stMetricValue"] { font-size: 1.4rem; }
      code { font-size: 0.8rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def dag_dot(steps: list[dict]) -> str:
    lines = ["digraph { rankdir=LR; node [shape=box style=\"rounded,filled\" color=\"#94a3b8\" fontname=Helvetica fontsize=10 margin=\"0.15,0.06\"]; edge [color=\"#94a3b8\" arrowsize=0.6];"]
    for s in steps:
        label = f"{s['step_id']}\\n{s['agent']}"
        if s.get("duration_ms"):
            label += f"\\n{s['duration_ms'] / 1000:.1f}s"
        lines.append(f'"{s["step_id"]}" [label="{label}" fillcolor="{STATUS_COLOR[s["status"]]}"];')
        for d in s["depends_on"]:
            lines.append(f'"{d}" -> "{s["step_id"]}";')
    return "\n".join(lines + ["}"])


def show_run(run: dict) -> None:
    t = run["totals"]
    cols = st.columns(5)
    cols[0].metric("Status", run["status"])
    cols[1].metric("Wall time", f"{t.get('wall_ms', 0) / 1000:.1f} s")
    cols[2].metric("Summed LLM time", f"{t.get('llm_ms', 0) / 1000:.1f} s")
    cols[3].metric("Tokens", f"{t.get('prompt_tokens', 0) + t.get('completion_tokens', 0):,}")
    cols[4].metric("Cost", f"${t.get('cost_usd', 0):.4f}")

    if any(s["status"] == "needs_review" for s in run["steps"]):
        st.warning("The last review did not end in a clear pass. Read it before using this output.")

    st.graphviz_chart(dag_dot(run["steps"]), width="content")

    for s in run["steps"]:
        extra = []
        if s["attempts"] and s["attempts"] > 1:
            extra.append(f"{s['attempts']} attempts")
        if s["revisions"]:
            extra.append(f"{s['revisions']} revision(s)")
        title = f"{s['step_id']} · {s['agent']} · {s['status']}" + (f" · {', '.join(extra)}" if extra else "")
        with st.expander(title, expanded=s["status"] == "failed"):
            st.caption(s["task"])
            if s["error"]:
                st.error(s["error"])
            if s["output"]:
                st.markdown(s["output"])
            if s["sources"]:
                st.caption("Sources: " + ", ".join(f"{x['source']} ({x['score']})" for x in s["sources"]))


# Each browser session gets its own workspace in memory. Nothing in it is saved.
if "workspace" not in st.session_state:
    st.session_state.workspace = Workspace(llm.LLM())
workspace: Workspace = st.session_state.workspace
kb, store = workspace.kb, workspace.store

st.sidebar.title("LLM Workflow Engine")
model_line = st.sidebar.empty()
page = st.sidebar.radio("Page", ["Run", "History", "Agents", "Knowledge base"], label_visibility="collapsed")
own_key = own_keys({"Groq": "https://console.groq.com/keys"})["Groq"]
if workspace.llm.api_key != own_key:
    workspace.use_model(llm.LLM("groq", api_key=own_key) if own_key else llm.LLM())
    st.session_state.pop("limit_message", None)

model_line.caption(f"{workspace.llm.provider} · {workspace.llm.model}  \n{len(kb)} chunks indexed")
if st.session_state.get("limit_message"):
    st.warning(f"{st.session_state.limit_message} Until then, runs use a mock model that returns placeholder text.")
elif workspace.llm.provider == "mock":
    st.info("Demo mode: a mock model returns placeholder text. No real language model is called. "
            "Add your own key in the sidebar to use a real one.")

# -- Run ----------------------------------------------------------------------
if page == "Run":
    st.header("Run a workflow")
    mode = st.radio("Workflow", list(TEMPLATES) + ["custom DAG"], horizontal=True)

    if mode == "custom DAG":
        example = [
            {"id": "research", "agent": "researcher", "task": "How should I pick a RAG chunk size?"},
            {"id": "draft", "agent": "writer", "task": "Write a one-page guide", "depends_on": ["research"]},
            {"id": "review", "agent": "reviewer", "task": "Check the guide", "depends_on": ["research", "draft"], "reviews": "draft"},
        ]
        raw = st.text_area("Steps (JSON)", json.dumps(example, indent=2), height=260)
        body = None
        try:
            body = {"steps": json.loads(raw)}
        except json.JSONDecodeError as exc:
            st.warning(f"Invalid JSON: {exc}")
    else:
        params = {p: st.text_input(p.replace("_", " ").capitalize(), max_chars=MAX_TASK_CHARS) for p in TEMPLATES[mode][1]}
        body = {"template": mode, "params": params}

    if st.button("Start", type="primary", disabled=body is None):
        try:
            name, steps = build_steps(RunIn(**body))
            workspace.engine.new_run(name, steps)  # finds mistakes before the limit is used
            if len(steps) > MAX_STEPS or any(len(s.task) > MAX_TASK_CHARS for s in steps):
                raise WorkflowError(f"use at most {MAX_STEPS} steps with {MAX_TASK_CHARS} characters each")
            server_llm = llm.LLM()
            if not own_key and server_llm.provider != "mock":
                message = limits.LIMITS.take(limits.visitor_id(st.context.headers), cost=most_model_calls(steps))
                st.session_state.limit_message = message
                workspace.use_model(llm.LLM("mock") if message else server_llm)
            st.session_state.run_id = workspace.start_run(name, steps)
            st.rerun()  # shows the model in use and the limit message
        except ValidationError as exc:
            st.error("; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()))
        except WorkflowError as exc:
            st.error(str(exc))

    run_id = st.session_state.get("run_id")
    if run_id:
        slot = st.empty()
        while True:
            run = store.get_run(run_id)
            with slot.container():
                show_run(run)
            if run["status"] != "running":
                break
            time.sleep(1)
        if run["status"] in ("failed", "partial") and not own_key:
            st.info("If the free model is busy, you can add your own key in the sidebar and start again.")

# -- History ------------------------------------------------------------------
elif page == "History":
    st.header("Recent runs")
    runs = store.list_runs()
    if not runs:
        st.info("No runs yet.")
    else:
        df = pd.DataFrame(
            [{
                "run": r["id"],
                "workflow": r["workflow"],
                "status": r["status"],
                "started": pd.to_datetime(r["started_at"], unit="s").strftime("%d %b %H:%M"),
                "wall s": round(r["totals"].get("wall_ms", 0) / 1000, 1),
                "tokens": r["totals"].get("prompt_tokens", 0) + r["totals"].get("completion_tokens", 0),
                "cost $": r["totals"].get("cost_usd", 0),
            } for r in runs]
        )
        st.dataframe(df, hide_index=True, width="stretch")
        chosen = st.selectbox("Open run", [r["id"] for r in runs])
        if chosen:
            show_run(store.get_run(chosen))

# -- Agents -------------------------------------------------------------------
elif page == "Agents":
    st.header("Agent metrics")
    rows = store.agent_metrics()
    if not rows:
        st.info("Run a workflow first.")
    else:
        df = pd.DataFrame(rows)
        df["success rate"] = (df["succeeded"] / df["steps"]).round(2)
        df["avg s"] = (df["avg_ms"] / 1000).round(2)
        st.dataframe(
            df[["agent", "steps", "success rate", "avg s", "tokens", "cost_usd", "retries", "revisions", "needs_review"]],
            hide_index=True, width="stretch",
        )
        left, right = st.columns(2)
        left.caption("Average step time (s)")
        left.bar_chart(df.set_index("agent")["avg s"])
        right.caption("Tokens")
        right.bar_chart(df.set_index("agent")["tokens"])

# -- Knowledge base -----------------------------------------------------------
else:
    st.header("Knowledge base")
    st.dataframe(pd.DataFrame(kb.sources().items(), columns=["source", "chunks"]), hide_index=True)

    q = st.text_input("Search")
    if q:
        hits = kb.search(q, k=5)
        for hit in hits:
            st.markdown(f"**{hit.source}** · score {hit.score:.2f}")
            st.caption(hit.text)
        if not hits:
            st.caption("Nothing relevant found.")

    st.subheader("Add a document")
    st.caption("Only you can see it. It is kept in memory and gone when you close or reload the page.")
    upload = st.file_uploader("Markdown or text file", type=["md", "txt"])
    name = st.text_input("Source name", value=upload.name.rsplit(".", 1)[0] if upload else "")
    text = upload.getvalue().decode("utf-8", "ignore") if upload else st.text_area("…or paste text", height=150)
    if st.button("Index", disabled=not (name and text)):
        if len(text) > MAX_DOCUMENT_CHARS:
            st.error(f"That is too long. The limit is {MAX_DOCUMENT_CHARS:,} characters.")
        else:
            st.success(f"Indexed {kb.add(text, name)} chunks from {name}.")
