"""Run a workflow from the terminal without the API.

    python -m llm_workflow_engine research_report topic="vector databases"
    python -m llm_workflow_engine compare topic_a=FAISS topic_b=Weaviate
"""
from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

from llm_workflow_engine.agents import build_agents
from llm_workflow_engine.llm import LLM
from llm_workflow_engine.rag import KnowledgeBase
from llm_workflow_engine.templates import TEMPLATES
from llm_workflow_engine.workflow import Engine


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in TEMPLATES:
        print(f"usage: python -m llm_workflow_engine <{'|'.join(TEMPLATES)}> key=value ...")
        return 2
    build, required = TEMPLATES[argv[0]]
    params = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    missing = [p for p in required if p not in params]
    if missing:
        print(f"missing params: {missing}")
        return 2

    load_dotenv(".env")
    llm = LLM()
    kb = KnowledgeBase()
    if len(kb) == 0:
        for path in sorted(Path("data/knowledge").glob("*.md")):
            kb.add(path.read_text(), source=path.stem)

    def show(run, sr):
        if sr.status in ("done", "needs_review", "failed", "skipped"):
            print(f"  {sr.step.id:<12} {sr.status:<12} {sr.duration_ms:>7.0f} ms  "
                  f"{sr.prompt_tokens + sr.completion_tokens:>6} tok  attempts={sr.attempts}")

    engine = Engine(build_agents(llm, kb), on_update=show)
    run = engine.new_run(argv[0], build(**{p: params[p] for p in required}))
    print(f"run {run.id} · {llm.provider}/{llm.model}")
    engine.execute(run)

    for sr in run.steps.values():
        print(f"\n===== {sr.step.id} ({sr.step.agent}) =====\n{sr.output or sr.error}")
    t = run.totals()
    print(f"\n{run.status} · wall {t['wall_ms']:.0f} ms · llm {t['llm_ms']:.0f} ms · "
          f"{t['prompt_tokens'] + t['completion_tokens']} tokens · ${t['cost_usd']:.5f}")
    return 0 if run.status == "done" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
