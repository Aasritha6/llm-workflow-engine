"""Visitors with their own API key. The network is replaced by a function that writes down which key
each request carried, so these tests see what a real provider would see."""
import os
from pathlib import Path

import pytest
import requests

from llm_workflow_engine import limits

testing = pytest.importorskip("streamlit.testing.v1")
DASHBOARD = str(Path(__file__).resolve().parent.parent / "ui" / "dashboard.py")
ANN, BOB, SERVER = "ann-own-key-1111", "bob-own-key-2222", "server-key-3333"


@pytest.fixture
def network(monkeypatch):
    class Network:
        rejected = set()
        while_waiting = None

    net = Network()
    net.requests = []

    def post(url, headers, json, timeout):
        key = headers["Authorization"].removeprefix("Bearer ")
        net.requests.append((key, json["messages"][-1]["content"]))
        if net.while_waiting:
            other_visitor, net.while_waiting = net.while_waiting, None
            other_visitor()
        reply = requests.Response()
        reply.status_code = 401 if key in net.rejected else 200
        reply._content = b'{"choices": [{"message": {"content": "fine\\nVERDICT: PASS"}, "finish_reason": "stop"}]}'
        return reply

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", SERVER)
    monkeypatch.setattr(limits, "LIMITS", limits.DailyLimits("test", per_visitor=0, total=0))
    return net


def click(page, label):
    next(b for b in page.button if b.label == label).click().run()
    assert not page.exception


def open_page(key):
    page = testing.AppTest.from_file(DASHBOARD, default_timeout=30).run()
    page.text_input(key="own_Groq").set_value(key).run()
    assert not page.exception
    if "workspace" in page.session_state:
        page.session_state.workspace.engine.backoff_s = 0
    return page


def ask(page, name):
    page.main.text_input[0].set_value(f"topic of {name}")
    click(page, "Start")


def test_two_visitors_at_the_same_time_only_use_their_own_key(network):
    ann, bob = open_page(ANN), open_page(BOB)
    network.while_waiting = lambda: ask(bob, "bob")  # Bob asks while Ann's first request is still open
    ask(ann, "ann")
    assert {key for key, text in network.requests if "ann" in text} == {ANN}
    assert {key for key, text in network.requests if "bob" in text} == {BOB}
    assert SERVER not in {key for key, _ in network.requests}
    assert ann.metric[0].value == bob.metric[0].value == "done"


def test_wrong_key_gives_a_clear_error_and_the_server_key_is_not_used(network, caplog):
    network.rejected = {ANN}
    page = open_page(ANN)
    ask(page, "ann")
    assert any("Groq rejected" in e.value for e in page.error)
    assert {key for key, _ in network.requests} == {ANN}
    shown = " ".join(box.value for box in [*page.error, *page.warning, *page.info, *page.caption, *page.markdown])
    assert ANN not in shown + caplog.text + str(page.query_params)
    assert ANN not in os.environ.values()


def test_text_that_is_not_a_key_is_refused_before_any_request(network):
    page = open_page("not a key\u2026")
    assert "doesn't look like a Groq key" in page.error[0].value
    assert network.requests == []


def test_remove_key_goes_back_to_the_free_tries(network):
    page = open_page(ANN)
    ask(page, "ann")
    click(page, "Remove key")
    assert page.session_state["own_Groq"] == ""
    asked = len(network.requests)
    ask(page, "ann")
    assert len(network.requests) == asked  # the free limit is 0 in these tests, so no request is made
    assert any("your limit of 0" in w.value for w in page.warning)
