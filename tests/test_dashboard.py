"""Opens the Streamlit dashboard against the real API, without a server or browser."""
import time
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

from llm_workflow_engine.api import create_app
from llm_workflow_engine.llm import LLM

testing = pytest.importorskip("streamlit.testing.v1")
DASHBOARD = str(Path(__file__).resolve().parent.parent / "ui" / "dashboard.py")


REPORT = {"template": "research_report", "params": {"topic": "FAISS"}}
# the researcher step below fails, so the run is partial although a review is still open
OPEN_REVIEW_AND_FAILED_STEP = {"steps": [
    {"id": "draft", "agent": "writer", "task": "x"},
    {"id": "review", "agent": "reviewer", "task": "x", "depends_on": ["draft"], "reviews": "draft"},
    {"id": "broken", "agent": "researcher", "task": "x"},
]}


@pytest.mark.parametrize("body, status", [(REPORT, "needs_review"), (OPEN_REVIEW_AND_FAILED_STEP, "partial")])
def test_dashboard_warns_about_an_open_review(tmp_path, monkeypatch, body, status):
    monkeypatch.setenv("MOCK_VERDICT", "REVISE")
    monkeypatch.setenv("WORKFLOW_API", "http://testserver")
    app = create_app(llm=LLM("mock"), data_dir=tmp_path, engine_kwargs={"backoff_s": 0})
    if status == "partial":
        app.state.engine.agents["researcher"].kb = "not a knowledge base"
    api = TestClient(app)
    monkeypatch.setattr(requests, "get", lambda url, params=None, timeout=None: api.get(url, params=params))

    run_id = api.post("/runs", json=body).json()["run_id"]
    while api.get(f"/runs/{run_id}").json()["status"] == "running":
        time.sleep(0.05)

    page = testing.AppTest.from_file(DASHBOARD, default_timeout=30).run()
    page.sidebar.radio[0].set_value("History").run()
    assert not page.exception
    assert page.metric[0].value == status
    assert "did not end in a clear pass" in page.warning[0].value
