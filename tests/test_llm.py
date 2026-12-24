import pytest
import requests

from llm_workflow_engine.llm import LLM, LLMError


class FakeResponse:
    status_code = 200

    def __init__(self, content, finish_reason="stop"):
        self.content = content
        self.finish_reason = finish_reason

    def json(self):
        return {"choices": [{"message": {"content": self.content}, "finish_reason": self.finish_reason}],
                "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000}}


@pytest.fixture
def groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    return LLM("groq")


def test_groq_default_model_is_not_a_retired_one(groq):
    # Groq shut down both Llama models for free and developer accounts on 16 Aug 2026
    assert groq.model not in ("llama-3.3-70b-versatile", "llama-3.1-8b-instant")


def test_groq_cost_comes_from_reported_usage(groq, monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **kw: FakeResponse("hello"))
    result = groq.complete("s", "p")
    assert result.text == "hello"
    assert result.cost_usd == pytest.approx(0.33 + 0.71)


def test_empty_groq_answer_is_an_error(groq, monkeypatch):
    # a reasoning model can spend its whole token budget before writing the answer
    monkeypatch.setattr(requests, "post", lambda *a, **kw: FakeResponse(""))
    with pytest.raises(LLMError, match="empty"):
        groq.complete("s", "p")


@pytest.mark.parametrize("reason, truncated", [("stop", False), ("length", True)])
def test_groq_answer_cut_off_at_the_token_limit_is_marked(groq, monkeypatch, reason, truncated):
    monkeypatch.setattr(requests, "post", lambda *a, **kw: FakeResponse("half an ans", reason))
    assert groq.complete("s", "p").truncated is truncated


def test_ollama_answer_cut_off_at_the_token_limit_is_marked(monkeypatch):
    class OllamaResponse:
        status_code = 200

        def json(self):
            return {"message": {"content": "half an ans"}, "done_reason": "length"}

    monkeypatch.setattr(requests, "post", lambda *a, **kw: OllamaResponse())
    assert LLM("ollama").complete("s", "p").truncated is True


def test_only_groq_calls_have_a_cost():
    assert LLM("mock", model="openai/gpt-oss-120b").complete("s", "p").cost_usd == 0


class Busy:
    status_code = 429
    text = "Rate limit reached"

    def __init__(self, seconds):
        self.headers = {"retry-after": seconds}


def test_groq_rate_limit_is_waited_out(groq, monkeypatch):
    waits, replies = [], [Busy("7"), FakeResponse("hello")]
    monkeypatch.setattr(requests, "post", lambda *a, **kw: replies.pop(0))
    monkeypatch.setattr("llm_workflow_engine.llm.time.sleep", waits.append)
    assert groq.complete("s", "p").text == "hello"
    assert waits == [7.0]


def test_groq_daily_limit_is_not_waited_out(groq, monkeypatch):
    waits = []
    monkeypatch.setattr(requests, "post", lambda *a, **kw: Busy("864"))
    monkeypatch.setattr("llm_workflow_engine.llm.time.sleep", waits.append)
    with pytest.raises(LLMError, match="request limit"):
        groq.complete("s", "p")
    assert waits == []
