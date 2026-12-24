"""LLM providers behind one function.

    complete(system, prompt) -> Completion(text, prompt_tokens, completion_tokens, latency_ms, cost_usd)

Providers:
  groq    OpenAI-compatible API, needs GROQ_API_KEY
  ollama  local model server, free
  mock    deterministic echo, used by tests and when nothing is configured
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

import requests

# Groq prices in USD per 1M tokens (input, output) from console.groq.com/docs/models, December 2026.
# A Groq model that is not listed counts as free; Ollama and mock are always free.
PRICES = {
    "openai/gpt-oss-120b": (0.33, 0.71),
    "openai/gpt-oss-20b": (0.17, 0.36),
}

MAX_WAIT_S = 30  # the per-minute limit clears within this time, the daily one does not


@dataclass
class Completion:
    text: str
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    cost_usd: float = 0.0
    truncated: bool = False  # the answer was cut off at the token limit


class LLMError(RuntimeError):
    pass


def _estimate_tokens(text: str) -> int:
    # ~4 characters per token for English; only used when the API doesn't report usage.
    return max(1, len(text) // 4)


class LLM:
    def __init__(self, provider: str | None = None, model: str | None = None, timeout: int = 120, api_key: str = ""):
        """api_key is a visitor's own Groq key. Without it, GROQ_API_KEY is used."""
        self.api_key = api_key
        self.provider = provider or os.getenv("LLM_PROVIDER") or ("groq" if os.getenv("GROQ_API_KEY") else "mock")
        self.timeout = timeout
        defaults = {"groq": "openai/gpt-oss-120b", "ollama": "llama3.1", "mock": "mock"}
        if self.provider not in defaults:
            raise ValueError(f"Unknown provider {self.provider!r}, expected one of {list(defaults)}")
        self.model = model or os.getenv("LLM_MODEL") or defaults[self.provider]

    def complete(self, system: str, prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> Completion:
        start = time.perf_counter()
        truncated = False
        if self.provider == "groq":
            text, p_tok, c_tok, truncated = self._groq(system, prompt, temperature, max_tokens)
        elif self.provider == "ollama":
            text, p_tok, c_tok, truncated = self._ollama(system, prompt, temperature, max_tokens)
        else:
            text, p_tok, c_tok = self._mock(system, prompt)
        in_price, out_price = PRICES.get(self.model, (0.0, 0.0)) if self.provider == "groq" else (0.0, 0.0)
        return Completion(
            text=text.strip(),
            provider=self.provider,
            model=self.model,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            latency_ms=(time.perf_counter() - start) * 1000,
            cost_usd=(p_tok * in_price + c_tok * out_price) / 1_000_000,
            truncated=truncated,
        )

    def _groq(self, system, prompt, temperature, max_tokens):
        key = self.api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise LLMError("GROQ_API_KEY is not set")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        for attempt in range(2):
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json=body,
                timeout=self.timeout,
            )
            if resp.status_code != 429:
                break
            wait_s = float(resp.headers.get("retry-after", 0))
            if attempt == 1 or wait_s > MAX_WAIT_S:
                raise LLMError("Groq's request limit is reached. Try again later.")
            time.sleep(wait_s)
        if resp.status_code == 401:
            raise LLMError("Groq rejected the API key.")
        if resp.status_code != 200:
            raise LLMError(f"Groq {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        usage = data.get("usage", {})
        choice = data["choices"][0]
        text = choice["message"]["content"]
        if not text:
            raise LLMError("Groq returned an empty answer")
        return (
            text,
            usage.get("prompt_tokens", _estimate_tokens(prompt)),
            usage.get("completion_tokens", _estimate_tokens(text)),
            choice.get("finish_reason") == "length",
        )

    def _ollama(self, system, prompt, temperature, max_tokens):
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        try:
            resp = requests.post(
                f"{base}/api/chat",
                json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": max_tokens},
                },
                timeout=self.timeout,
            )
        except requests.ConnectionError as exc:
            raise LLMError(f"Ollama not reachable at {base}") from exc
        if resp.status_code != 200:
            raise LLMError(f"Ollama {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        text = data["message"]["content"]
        return (
            text,
            data.get("prompt_eval_count", _estimate_tokens(prompt)),
            data.get("eval_count", _estimate_tokens(text)),
            data.get("done_reason") == "length",
        )

    def _mock(self, system, prompt):
        # Short, deterministic and obviously fake, but it echoes the task and how much
        # upstream context arrived, so tests can check that context really flows between agents.
        delay_ms = float(os.getenv("MOCK_LATENCY_MS", "0"))  # handy for demoing parallelism
        if delay_ms:
            time.sleep(delay_ms / 1000)
        role = system.split(".")[0]
        task = prompt.split("\n", 1)[0][:120]
        context_chars = len(prompt.split("## Input from earlier steps", 1)[1]) if "## Input from earlier steps" in prompt else 0
        text = f"[mock] {role}\nTask: {task}\nReceived {context_chars} chars of upstream context."
        if "reviewer" in system.lower():
            text += f"\nVERDICT: {os.getenv('MOCK_VERDICT', 'PASS')}"  # REVISE shows the revision path
        return text, _estimate_tokens(system + prompt), _estimate_tokens(text)
