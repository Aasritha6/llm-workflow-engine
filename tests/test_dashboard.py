"""Opens the Streamlit dashboard without a server or browser."""
import json
from pathlib import Path

import pytest

from llm_workflow_engine import limits
from llm_workflow_engine.llm import LLM

testing = pytest.importorskip("streamlit.testing.v1")
DASHBOARD = str(Path(__file__).resolve().parent.parent / "ui" / "dashboard.py")

# the coder step below fails, so the run is partial although a review is still open
OPEN_REVIEW_AND_FAILED_STEP = [
    {"id": "draft", "agent": "writer", "task": "x"},
    {"id": "review", "agent": "reviewer", "task": "x", "depends_on": ["draft"], "reviews": "draft"},
    {"id": "broken", "agent": "coder", "task": "x"},
]


def open_page():
    page = testing.AppTest.from_file(DASHBOARD, default_timeout=30).run()
    assert not page.exception
    return page


def click(page, label):
    next(b for b in page.button if b.label == label).click().run()
    assert not page.exception


def go_to(page, name):
    page.sidebar.radio[0].set_value(name).run()
    assert not page.exception


def run_report(page, topic="FAISS"):
    page.text_input[0].set_value(topic)
    click(page, "Start")


def test_dashboard_runs_a_workflow_without_an_api_server():
    page = open_page()
    run_report(page)
    assert page.metric[0].value == "done"


def test_dashboard_warns_about_an_open_review(monkeypatch):
    monkeypatch.setenv("MOCK_VERDICT", "REVISE")
    page = open_page()
    run_report(page)
    assert page.metric[0].value == "needs_review"
    assert "did not end in a clear pass" in page.warning[0].value


def test_dashboard_warns_about_an_open_review_in_a_partial_run(monkeypatch):
    monkeypatch.setenv("MOCK_VERDICT", "REVISE")
    page = open_page()
    page.session_state.workspace.engine.backoff_s = 0
    page.session_state.workspace.engine.agents["coder"].llm = "not a model"
    page.radio[0].set_value("custom DAG").run()
    page.text_area[0].set_value(json.dumps(OPEN_REVIEW_AND_FAILED_STEP))
    click(page, "Start")
    assert page.metric[0].value == "partial"
    assert "did not end in a clear pass" in page.warning[0].value


def test_two_visitors_do_not_share_runs_or_documents():
    ann, bob = open_page(), open_page()
    run_report(ann)
    go_to(ann, "Knowledge base")
    ann.text_input[1].set_value("secret-plan").run()
    ann.text_area[0].set_value("Our secret plan is to paint the office green.").run()
    click(ann, "Index")
    assert "secret-plan" in ann.session_state.workspace.kb.sources()

    go_to(bob, "History")
    assert "No runs yet" in bob.info[-1].value
    assert "secret-plan" not in bob.session_state.workspace.kb.sources()


def test_visitor_documents_are_not_written_to_disk(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKFLOW_DATA", str(tmp_path))
    page = open_page()
    page.session_state.workspace.kb.add("Private text.", "mine")
    run_report(page)
    assert list(tmp_path.rglob("*")) == []


def test_page_says_when_the_mock_model_is_used():
    assert any("mock model" in box.value for box in open_page().info)


@pytest.mark.parametrize("steps", ['[1, 2]', '{"a": 1}', '[{"id": "a"}]', "[]"])
def test_bad_custom_steps_show_an_error(steps):
    page = open_page()
    page.radio[0].set_value("custom DAG").run()
    page.text_area[0].set_value(steps)
    click(page, "Start")
    assert page.error


def test_too_many_custom_steps_are_refused():
    page = open_page()
    page.radio[0].set_value("custom DAG").run()
    page.text_area[0].set_value(json.dumps([{"id": str(i), "agent": "writer", "task": "x"} for i in range(9)]))
    click(page, "Start")
    assert "at most" in page.error[0].value


def test_over_the_limit_a_run_uses_the_mock_model(monkeypatch):
    class PretendRealModel(LLM):
        def __init__(self, provider=None, **kwargs):
            super().__init__("mock")
            self.provider = provider or "groq"

        def complete(self, *args, **kwargs):
            return LLM("mock").complete(*args, **kwargs)

    monkeypatch.setattr("llm_workflow_engine.llm.LLM", PretendRealModel)
    monkeypatch.setattr(limits, "LIMITS", limits.DailyLimits("test", per_visitor=5, total=99))
    page = open_page()
    run_report(page)  # a report takes up to 5 model calls: 3 steps and one revision
    assert page.metric[0].value == "done"
    assert page.session_state.workspace.llm.provider == "groq" and not page.warning
    first_run = page.session_state.run_id
    run_report(page)
    assert "your limit of 5" in page.warning[0].value and "your own key" in page.warning[0].value
    assert page.session_state.workspace.llm.provider == "mock"
    assert page.session_state.run_id != first_run and page.metric[0].value == "done"
