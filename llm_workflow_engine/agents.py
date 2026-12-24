"""The four agents. Each one is a system prompt plus a way of building its user
prompt; only the researcher has a tool (knowledge-base search)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from llm_workflow_engine.llm import LLM, Completion
from llm_workflow_engine.rag import Hit, KnowledgeBase


@dataclass
class AgentResult:
    text: str
    completion: Completion
    sources: list[Hit] = field(default_factory=list)


class Agent:
    name = "agent"
    system = ""

    def __init__(self, llm: LLM):
        self.llm = llm

    def build_prompt(self, task: str, upstream: dict[str, str]) -> str:
        prompt = task
        if upstream:
            prompt += "\n\n## Input from earlier steps\n"
            for step_id, text in upstream.items():
                prompt += f"\n### {step_id}\n{text}\n"
        return prompt

    def run(self, task: str, upstream: dict[str, str]) -> AgentResult:
        completion = self.llm.complete(self.system, self.build_prompt(task, upstream))
        return AgentResult(text=completion.text, completion=completion)


class Researcher(Agent):
    name = "researcher"
    system = (
        "You are a researcher. Answer using the knowledge-base excerpts provided and say "
        "which source each point comes from, like [source]. If the excerpts don't cover "
        "something, say so instead of guessing. Output: a short summary, then bullet-point findings."
    )

    def __init__(self, llm: LLM, kb: KnowledgeBase | None):
        super().__init__(llm)
        self.kb = kb

    def run(self, task: str, upstream: dict[str, str]) -> AgentResult:
        hits = self.kb.search(task, k=5) if self.kb is not None else []
        prompt = self.build_prompt(task, upstream)
        if hits:
            excerpts = "\n\n".join(f"[{h.source}] {h.text}" for h in hits)
            prompt = f"{prompt}\n\n## Knowledge base excerpts\n{excerpts}"
        else:
            prompt += "\n\n(No relevant knowledge-base excerpts were found.)"
        completion = self.llm.complete(self.system, prompt)
        return AgentResult(text=completion.text, completion=completion, sources=hits)


class Writer(Agent):
    name = "writer"
    system = (
        "You are a technical writer. Turn the input from earlier steps into clear markdown "
        "for engineers: short paragraphs, headings, no filler. Don't add facts that aren't in the input."
    )


class Coder(Agent):
    name = "coder"
    system = (
        "You are a Python engineer. Write a small, complete, runnable solution with type hints "
        "and a couple of pytest tests. Explain design choices in at most five bullet points."
    )


class Reviewer(Agent):
    name = "reviewer"
    system = (
        "You are a strict reviewer. Check the input for factual errors, unsupported claims, "
        "missing requirements and bugs. List concrete problems, then end with exactly one line: "
        "'VERDICT: PASS' or 'VERDICT: REVISE'."
    )


def parse_verdict(text: str) -> str:
    """Returns 'pass', 'revise' or 'unclear', from the last verdict in the review.

    A pass has to be exactly 'VERDICT: PASS', ignoring markdown and punctuation, so an
    odd or missing verdict is never mistaken for approval."""
    verdicts = re.findall(r"VERDICT[\W_]*(.*)", text, re.I)
    if not verdicts:
        return "unclear"
    words = re.findall(r"[a-z]+", verdicts[-1].lower())
    if words == ["pass"]:
        return "pass"
    return "revise" if words[:1] == ["revise"] else "unclear"


def build_agents(llm: LLM, kb: KnowledgeBase | None) -> dict[str, Agent]:
    return {
        "researcher": Researcher(llm, kb),
        "writer": Writer(llm),
        "coder": Coder(llm),
        "reviewer": Reviewer(llm),
    }
