"""Workflow engine: runs a DAG of agent steps.

- Validation: unknown agents, unknown dependencies, duplicate ids and cycles are
  rejected before anything runs (cycle check is Kahn's algorithm).
- Scheduling: every step whose dependencies have all succeeded is submitted to a
  thread pool, so independent branches run at the same time. LLM calls are
  network-bound, so threads are enough; no asyncio needed.
- Context: each step receives the outputs of its direct dependencies.
- Retries: a failing step is retried with exponential backoff. If it still fails,
  everything downstream of it is marked skipped and the rest of the DAG carries on.
- Review gate: a reviewer step can name a step it `reviews`. On 'VERDICT: REVISE'
  that step is re-run once with the review attached, then reviewed again.
"""
from __future__ import annotations

import time
import uuid
from collections import deque
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from typing import Callable

from helix.agents import Agent, AgentResult, parse_verdict


@dataclass
class Step:
    id: str
    agent: str
    task: str
    depends_on: list[str] = field(default_factory=list)
    reviews: str | None = None  # only for reviewer steps


@dataclass
class StepRun:
    step: Step
    status: str = "pending"  # pending | running | done | failed | skipped
    output: str = ""
    error: str = ""
    attempts: int = 0
    revisions: int = 0
    started_at: float | None = None
    finished_at: float | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    llm_ms: float = 0.0
    sources: list[dict] = field(default_factory=list)

    @property
    def duration_ms(self) -> float:
        if self.started_at is None or self.finished_at is None:
            return 0.0
        return (self.finished_at - self.started_at) * 1000

    def add_usage(self, result: AgentResult) -> None:
        c = result.completion
        self.prompt_tokens += c.prompt_tokens
        self.completion_tokens += c.completion_tokens
        self.cost_usd += c.cost_usd
        self.llm_ms += c.latency_ms


@dataclass
class Run:
    id: str
    workflow: str
    steps: dict[str, StepRun]
    status: str = "running"  # running | done | partial | failed
    started_at: float = field(default_factory=time.time)
    finished_at: float | None = None

    @property
    def duration_ms(self) -> float:
        end = self.finished_at or time.time()
        return (end - self.started_at) * 1000

    def totals(self) -> dict:
        runs = self.steps.values()
        return {
            "prompt_tokens": sum(s.prompt_tokens for s in runs),
            "completion_tokens": sum(s.completion_tokens for s in runs),
            "cost_usd": round(sum(s.cost_usd for s in runs), 6),
            "llm_ms": round(sum(s.llm_ms for s in runs), 1),
            "wall_ms": round(self.duration_ms, 1),
        }


class WorkflowError(ValueError):
    pass


def validate(steps: list[Step], agents: dict[str, Agent]) -> list[str]:
    """Returns a valid execution order, or raises WorkflowError."""
    ids = [s.id for s in steps]
    if not steps:
        raise WorkflowError("workflow has no steps")
    if len(ids) != len(set(ids)):
        raise WorkflowError("duplicate step ids")
    by_id = {s.id: s for s in steps}
    for s in steps:
        if s.agent not in agents:
            raise WorkflowError(f"step {s.id!r}: unknown agent {s.agent!r}")
        for d in s.depends_on:
            if d not in by_id:
                raise WorkflowError(f"step {s.id!r} depends on unknown step {d!r}")
        if s.reviews is not None:
            if s.agent != "reviewer":
                raise WorkflowError(f"step {s.id!r}: only reviewer steps can review")
            if s.reviews not in s.depends_on:
                raise WorkflowError(f"step {s.id!r} must depend on the step it reviews")

    indegree = {s.id: len(s.depends_on) for s in steps}
    children: dict[str, list[str]] = {s.id: [] for s in steps}
    for s in steps:
        for d in s.depends_on:
            children[d].append(s.id)
    queue = deque(i for i, n in indegree.items() if n == 0)
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    if len(order) != len(steps):
        stuck = sorted(set(ids) - set(order))
        raise WorkflowError(f"cycle detected among steps: {stuck}")
    return order


class Engine:
    def __init__(
        self,
        agents: dict[str, Agent],
        max_workers: int = 4,
        max_retries: int = 2,
        backoff_s: float = 1.0,
        max_revisions: int = 1,
        on_update: Callable[[Run, StepRun], None] | None = None,
    ):
        self.agents = agents
        self.max_workers = max_workers
        self.max_retries = max_retries
        self.backoff_s = backoff_s
        self.max_revisions = max_revisions
        self.on_update = on_update or (lambda run, step: None)

    def new_run(self, workflow: str, steps: list[Step]) -> Run:
        validate(steps, self.agents)
        return Run(id=uuid.uuid4().hex[:12], workflow=workflow, steps={s.id: StepRun(step=s) for s in steps})

    def execute(self, run: Run) -> Run:
        pending = set(run.steps)
        running: dict[Future, str] = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            while pending or running:
                for step_id in sorted(pending):
                    sr = run.steps[step_id]
                    dep_status = [run.steps[d].status for d in sr.step.depends_on]
                    if any(s in ("failed", "skipped") for s in dep_status):
                        sr.status = "skipped"
                        sr.error = "an upstream step failed"
                        pending.discard(step_id)
                        self.on_update(run, sr)
                    elif all(s == "done" for s in dep_status):
                        sr.status = "running"
                        sr.started_at = time.time()
                        pending.discard(step_id)
                        self.on_update(run, sr)
                        running[pool.submit(self._run_step, run, sr)] = step_id
                if not running:
                    continue  # only skips happened this pass; loop again to cascade them
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for fut in done:
                    running.pop(fut)
                    fut.result()  # _run_step never raises; this surfaces programming errors

        statuses = {s.status for s in run.steps.values()}
        run.status = "done" if statuses == {"done"} else ("failed" if "done" not in statuses else "partial")
        run.finished_at = time.time()
        return run

    # -- one step ------------------------------------------------------------
    def _run_step(self, run: Run, sr: StepRun) -> None:
        try:
            result = self._call_with_retry(run, sr, sr.step.task)
            sr.output = result.text
            sr.sources = [{"source": h.source, "score": round(h.score, 3)} for h in result.sources]

            if sr.step.reviews:
                self._review_loop(run, sr, result)
            sr.status = "done"
        except Exception as exc:  # noqa: BLE001 - a failed step must not crash the run
            sr.status = "failed"
            sr.error = f"{type(exc).__name__}: {exc}"
        finally:
            sr.finished_at = time.time()
            self.on_update(run, sr)

    def _call_with_retry(self, run: Run, sr: StepRun, task: str) -> AgentResult:
        agent = self.agents[sr.step.agent]
        upstream = {d: run.steps[d].output for d in sr.step.depends_on}
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            sr.attempts += 1
            try:
                result = agent.run(task, upstream)
                sr.add_usage(result)
                return result
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(self.backoff_s * (2**attempt))
        raise last_exc  # type: ignore[misc]

    def _review_loop(self, run: Run, review: StepRun, result: AgentResult) -> None:
        target = run.steps[review.step.reviews]
        while parse_verdict(result.text) == "revise" and review.revisions < self.max_revisions:
            review.revisions += 1
            target.revisions += 1
            revised = self._call_with_retry(
                run,
                target,
                f"{target.step.task}\n\nA reviewer asked for changes. Fix these problems:\n{result.text}",
            )
            target.output = revised.text
            self.on_update(run, target)
            result = self._call_with_retry(run, review, review.step.task)
            review.output = result.text
