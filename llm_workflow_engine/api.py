"""FastAPI service.

POST /runs            start a run (template or custom DAG); returns immediately
GET  /runs            recent runs
GET  /runs/{id}       one run with every step's output, tokens, cost and timing
GET  /metrics         per-agent success rate, latency, tokens, retries
POST /kb/documents    add a document to the knowledge base
GET  /kb/search       query the knowledge base
GET  /health
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from llm_workflow_engine.agents import build_agents
from llm_workflow_engine.llm import LLM
from llm_workflow_engine.rag import KnowledgeBase
from llm_workflow_engine.store import Store
from llm_workflow_engine.templates import TEMPLATES
from llm_workflow_engine.workflow import Engine, Step, WorkflowError

load_dotenv(".env")  # must run before any setting below is read; real environment variables win
DATA_DIR = Path(os.getenv("WORKFLOW_DATA", "data"))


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


class DocIn(BaseModel):
    source: str
    text: str


def create_app(llm: LLM | None = None, data_dir: Path = DATA_DIR, engine_kwargs: dict | None = None) -> FastAPI:
    app = FastAPI(title="LLM Workflow Engine", version="2.0")
    llm = llm or LLM()
    kb = KnowledgeBase(data_dir / "index")
    store = Store(data_dir / "workflow.db")
    engine = Engine(build_agents(llm, kb), on_update=store.save_step, **(engine_kwargs or {}))

    if len(kb) == 0:
        # First start: index the bundled notes so the researcher has something to cite.
        for path in sorted(Path("data/knowledge").glob("*.md")):
            kb.add(path.read_text(), source=path.stem)

    app.state.kb, app.state.store, app.state.engine = kb, store, engine

    @app.get("/health")
    def health():
        return {"ok": True, "provider": llm.provider, "model": llm.model, "kb_chunks": len(kb)}

    @app.get("/templates")
    def templates():
        return {name: params for name, (_, params) in TEMPLATES.items()}

    @app.post("/runs", status_code=202)
    def start_run(body: RunIn):
        if body.steps:
            steps = [Step(**s.model_dump()) for s in body.steps]
            name = body.name or "custom"
        elif body.template in TEMPLATES:
            build, required = TEMPLATES[body.template]
            missing = [p for p in required if not body.params.get(p)]
            if missing:
                raise HTTPException(422, f"missing params: {missing}")
            steps = build(**{p: body.params[p] for p in required})
            name = body.template
        else:
            raise HTTPException(422, f"give either 'steps' or a template from {list(TEMPLATES)}")

        try:
            run = engine.new_run(name, steps)
        except WorkflowError as exc:
            raise HTTPException(422, str(exc)) from exc
        store.save_run(run)

        def work():
            engine.execute(run)
            store.save_run(run)

        threading.Thread(target=work, daemon=True).start()
        return {"run_id": run.id}

    @app.get("/runs")
    def list_runs(limit: int = 50):
        return store.list_runs(limit)

    @app.get("/runs/{run_id}")
    def get_run(run_id: str):
        run = store.get_run(run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        return run

    @app.get("/metrics")
    def metrics():
        return store.agent_metrics()

    @app.post("/kb/documents")
    def add_document(doc: DocIn):
        if not doc.text.strip():
            raise HTTPException(422, "empty document")
        return {"source": doc.source, "chunks": kb.add(doc.text, doc.source), "total_chunks": len(kb)}

    @app.get("/kb/sources")
    def kb_sources():
        return kb.sources()

    @app.get("/kb/search")
    def kb_search(q: str, k: int = Query(4, ge=1)):
        return [h.__dict__ for h in kb.search(q, k=k)]

    return app


app = create_app() if os.getenv("WORKFLOW_NO_APP") is None else None
