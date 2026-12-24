"""Everything one set of runs needs: knowledge base, run history and engine.

The API has one workspace on disk. The dashboard gives every visitor their own
in memory, so visitors never see each other's runs or documents.
"""
from __future__ import annotations

import threading
from pathlib import Path

from pydantic import BaseModel, Field

from llm_workflow_engine.agents import build_agents
from llm_workflow_engine.llm import LLM
from llm_workflow_engine.rag import KnowledgeBase
from llm_workflow_engine.store import Store
from llm_workflow_engine.templates import TEMPLATES
from llm_workflow_engine.workflow import Engine, Step, WorkflowError


class StepIn(BaseModel):
    id: str
    agent: str
    task: str
    depends_on: list[str] = []
    reviews: str | None = None


class RunIn(BaseModel):
    template: str | None = Field(None, description=f"one of {list(TEMPLATES)}")
    params: dict[str, str] = {}
    steps: list[StepIn] | None = Field(None, description="custom DAG instead of a template")
    name: str | None = None


def build_steps(body: RunIn) -> tuple[str, list[Step]]:
    """The workflow's name and steps, or a WorkflowError that says what is wrong."""
    if body.steps:
        return body.name or "custom", [Step(**s.model_dump()) for s in body.steps]
    if body.template not in TEMPLATES:
        raise WorkflowError(f"give either 'steps' or a template from {list(TEMPLATES)}")
    build, required = TEMPLATES[body.template]
    missing = [p for p in required if not body.params.get(p)]
    if missing:
        raise WorkflowError(f"missing params: {missing}")
    return body.template, build(**{p: body.params[p] for p in required})


def most_model_calls(steps: list[Step]) -> int:
    """One call per step, plus a new draft and a second review for each reviewed step."""
    return len(steps) + 2 * sum(s.reviews is not None for s in steps)


class Workspace:
    def __init__(self, llm: LLM, data_dir: Path | None = None, engine_kwargs: dict | None = None):
        """Without a data_dir, nothing is written to disk."""
        self.engine_kwargs = engine_kwargs or {}
        self.kb = KnowledgeBase(data_dir / "index" if data_dir else None)
        self.store = Store(data_dir / "workflow.db" if data_dir else ":memory:")
        self.use_model(llm)
        if len(self.kb) == 0:
            # First start: index the bundled notes so the researcher has something to cite.
            for path in sorted(Path("data/knowledge").glob("*.md")):
                self.kb.add(path.read_text(), source=path.stem)

    def use_model(self, llm: LLM) -> None:
        self.llm = llm
        self.engine = Engine(build_agents(llm, self.kb), on_update=self.store.save_step, **self.engine_kwargs)

    def start_run(self, name: str, steps: list[Step]) -> str:
        """Check the steps, run them on another thread and return the run's id."""
        engine = self.engine
        run = engine.new_run(name, steps)
        self.store.save_run(run)

        def work():
            engine.execute(run)
            self.store.save_run(run)

        threading.Thread(target=work, daemon=True).start()
        return run.id
