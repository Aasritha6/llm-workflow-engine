"""Opens the Streamlit dashboard against the real API, without a server or browser."""
import time
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

from helix.api import create_app
from helix.llm import LLM

testing = pytest.importorskip("streamlit.testing.v1")
DASHBOARD = str(Path(__file__).resolve().parent.parent / "ui" / "dashboard.py")


def test_dashboard_shows_a_needs_review_run(tmp_path, monkeypatch):
    monkeypatch.setenv("MOCK_VERDICT", "REVISE")
    monkeypatch.setenv("HELIX_API", "http://testserver")
    api = TestClient(create_app(llm=LLM("mock"), data_dir=tmp_path))
    monkeypatch.setattr(requests, "get", lambda url, params=None, timeout=None: api.get(url, params=params))

    run_id = api.post("/runs", json={"template": "research_report", "params": {"topic": "FAISS"}}).json()["run_id"]
    while api.get(f"/runs/{run_id}").json()["status"] == "running":
        time.sleep(0.05)

    page = testing.AppTest.from_file(DASHBOARD, default_timeout=30).run()
    page.sidebar.radio[0].set_value("History").run()
    assert not page.exception
    assert page.metric[0].value == "needs_review"
    assert "did not end in a clear pass" in page.warning[0].value
