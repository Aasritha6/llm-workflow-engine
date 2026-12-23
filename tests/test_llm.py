import pytest
import requests

from helix.llm import LLM, LLMError


class FakeResponse:
    status_code = 200

    def __init__(self, content):
        self.content = content

    def json(self):
        return {"choices": [{"message": {"content": self.content}}],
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
