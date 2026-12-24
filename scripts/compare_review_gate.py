"""Does the review gate improve a report? Compares each draft before and after review.

    python scripts/compare_review_gate.py

Each topic runs once through research -> draft -> review. The first draft is what you
would get with the gate off; the draft at the end is what you get with it on. Using the
same first draft for both sides means the gate is the only difference between them.

Score = share of expected terms that appear in the draft. The terms were picked by hand
from the notes in data/knowledge. It is a rough check of coverage, not of writing quality.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from llm_workflow_engine.agents import build_agents  # noqa: E402
from llm_workflow_engine.llm import LLM  # noqa: E402
from llm_workflow_engine.rag import KnowledgeBase  # noqa: E402
from llm_workflow_engine.templates import research_report  # noqa: E402
from llm_workflow_engine.workflow import Engine  # noqa: E402

TOPICS = {
    "how a basic RAG pipeline works": ["chunk", "overlap", "embed", "MiniLM", "384", "FAISS"],
    "FAISS compared with a dedicated vector database": ["in-process", "metadata", "Weaviate", "Qdrant", "replication", "filter"],
    "measuring the cost of LLM calls": ["latency", "tokens", "cost", "usage", "prompt_tokens", "estimat"],
    "coordinating several LLM agents": ["pipeline", "router", "planner", "researcher", "reviewer", "debug"],
}


def score(text: str, terms: list[str]) -> float:
    return round(sum(t.lower() in text.lower() for t in terms) / len(terms), 3)


def run_topic(agents: dict, topic: str, terms: list[str], backoff_s: float) -> dict:
    first = {}

    def keep_first_draft(run, sr):
        if sr.step.id == "draft" and sr.status == "done" and not first:
            first.update(text=sr.output, totals=run.totals())

    # Long waits between retries, because free API plans limit requests per minute.
    engine = Engine(agents, max_retries=4, backoff_s=backoff_s, on_update=keep_first_draft)
    run = engine.execute(engine.new_run("research_report", research_report(topic)))
    row = {"topic": topic, "status": run.status}
    if run.status not in ("done", "needs_review"):
        row["errors"] = [sr.error for sr in run.steps.values() if sr.error]
        return row

    final, totals = run.steps["draft"], run.totals()
    row["revised"] = final.revisions > 0
    row["gate_off"] = {"score": score(first["text"], terms), **first["totals"], "text": first["text"]}
    row["gate_on"] = {"score": score(final.output, terms), **totals, "text": final.output}
    row["review"] = run.steps["review"].output
    return row


def average(rows: list[dict], side: str) -> dict:
    keys = ["score", "prompt_tokens", "completion_tokens", "cost_usd", "wall_ms"]
    return {k: round(sum(r[side][k] for r in rows) / len(rows), 6) for k in keys}


def main() -> int:
    load_dotenv(".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=1, help="runs per topic")
    parser.add_argument("--backoff", type=float, default=5.0, help="seconds before the first retry")
    parser.add_argument("--out", type=Path, help="default: results/review_gate_<provider>.json")
    args = parser.parse_args()

    llm = LLM()
    out = args.out or REPO / "results" / f"review_gate_{llm.provider}.json"
    with tempfile.TemporaryDirectory() as folder:  # only the bundled notes, not documents you added
        kb = KnowledgeBase(folder)
        for path in sorted((REPO / "data" / "knowledge").glob("*.md")):
            kb.add(path.read_text(), source=path.stem)
        agents = build_agents(llm, kb)
        rows = []
        for topic, terms in TOPICS.items():
            for _ in range(args.repeats):
                rows.append(run_topic(agents, topic, terms, args.backoff))
                print(f"{rows[-1]['status']:<13} {topic}")

    ok = [r for r in rows if "gate_on" in r]
    report = {
        "provider": llm.provider,
        "model": llm.model,
        "date": time.strftime("%Y-%m-%d"),
        "warning": "Mock model: these numbers say nothing about quality." if llm.provider == "mock" else None,
        "runs": len(rows),
        "failed": len(rows) - len(ok),
        "revised": sum(r["revised"] for r in ok),
        "gate_off": average(ok, "gate_off") if ok else None,
        "gate_on": average(ok, "gate_on") if ok else None,
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))

    if report["warning"]:
        print(report["warning"])
    print(f"{len(ok)} of {len(rows)} runs finished, {report['revised']} revised")
    if ok:
        print("gate off:", report["gate_off"])
        print("gate on: ", report["gate_on"])
    print(f"saved {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
