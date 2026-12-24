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
  that step is re-run once with its previous draft and the review attached, then
  reviewed again. If the last verdict is not a clear PASS the run ends as needs_review.
  Other steps that use the reviewed step wait until its review has finished.
"""
from __future__ import annotations

import time
import uuid
from collections import deque
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from typing import Callable

from llm_workflow_engine.agents import Agent, AgentResult, parse_verdict


def seconds_since(monotonic_start: float) -> float:
    """Elapsed time by the monotonic clock, which ignores corrections of the system clock."""
    return time.monotonic() - monotonic_start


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
    status: str = "pending"  # pending | running | done | needs_review | failed | skipped
    output: str = ""
    error: str = ""
    attempts: int = 0
    revisions: int = 0
    started_at: float | None = None
    monotonic_start: float = 0.0  # started_at says when, this measures how long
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
    status: str = "running"  # running | done | needs_review | partial | failed
    started_at: float = field(default_factory=time.time)
    monotonic_start: float = field(default_factory=time.monotonic)
    finished_at: float | None = None

    @property
    def duration_ms(self) -> float:
        if self.finished_at is None:
            return seconds_since(self.monotonic_start) * 1000
        return (self.finished_at - self.started_at) * 1000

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


def find_waits(steps: list[Step]) -> dict[str, set[str]]:
    """Which steps each step waits for: its dependencies, plus the reviewer of any
    dependency, so that nothing uses a draft that may still be revised."""
    reviewer_of = {s.reviews: s.id for s in steps if s.reviews}
    waits = {}
    for s in steps:
        reviewers = {reviewer_of[d] for d in s.depends_on if d in reviewer_of}
        waits[s.id] = set(s.depends_on) | (reviewers - {s.id})
    return waits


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

    reviewed = [s.reviews for s in steps if s.reviews]
    if len(reviewed) != len(set(reviewed)):
        raise WorkflowError("a step can't have more than one reviewer")

    waits = find_waits(steps)
    indegree = {s.id: len(waits[s.id]) for s in steps}
    children: dict[str, list[str]] = {s.id: [] for s in steps}
    for s in steps:
        for d in waits[s.id]:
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
        raise WorkflowError(
            f"cycle detected among steps: {stuck} (a step that uses a reviewed step also waits for that review)"
        )
    return order


def _verdict(review: AgentResult) -> str:
    # A review that was cut off may have lost its real verdict.
    return "unclear" if review.completion.truncated else parse_verdict(review.text)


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
        waits = find_waits([sr.step for sr in run.steps.values()])
        finished = ("done", "needs_review", "failed", "skipped")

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
                    elif all(run.steps[w].status in finished for w in waits[step_id]):
                        sr.status = "running"
                        sr.started_at = time.time()
                        sr.monotonic_start = time.monotonic()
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
        if statuses == {"done"}:
            run.status = "done"
        elif statuses == {"done", "needs_review"}:
            run.status = "needs_review"
        else:
            run.status = "partial" if "done" in statuses else "failed"
        run.finished_at = run.started_at + seconds_since(run.monotonic_start)
        return run

    # -- one step ------------------------------------------------------------
    def _run_step(self, run: Run, sr: StepRun) -> None:
        try:
            result = self._call_with_retry(run, sr)
            sr.output = result.text
            sr.sources = [{"source": h.source, "score": round(h.score, 3)} for h in result.sources]

            approved = self._review_loop(run, sr, result) if sr.step.reviews else True
            sr.status = "done" if approved else "needs_review"
        except Exception as exc:  # noqa: BLE001 - a failed step must not crash the run
            sr.status = "failed"
            sr.error = f"{type(exc).__name__}: {exc}"
        finally:
            sr.finished_at = sr.started_at + seconds_since(sr.monotonic_start)
            self.on_update(run, sr)

    def _call_with_retry(self, run: Run, sr: StepRun, feedback: dict[str, str] | None = None) -> AgentResult:
        agent = self.agents[sr.step.agent]
        upstream = {d: run.steps[d].output for d in sr.step.depends_on}
        upstream.update(feedback or {})
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            sr.attempts += 1
            try:
                result = agent.run(sr.step.task, upstream)
                sr.add_usage(result)
                return result
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(self.backoff_s * (2**attempt))
        raise last_exc  # type: ignore[misc]

    def _review_loop(self, run: Run, review: StepRun, result: AgentResult) -> bool:
        """Returns True if the last verdict is a pass."""
        target = run.steps[review.step.reviews]
        while _verdict(result) == "revise" and review.revisions < self.max_revisions:
            review.revisions += 1
            target.revisions += 1
            feedback = {
                "your previous draft": target.output,
                "review of that draft": f"Rewrite the draft to fix these problems:\n{result.text}",
            }
            revised = self._call_with_retry(run, target, feedback)
            target.output = revised.text
            self.on_update(run, target)
            result = self._call_with_retry(run, review)
            review.output = result.text
        return _verdict(result) == "pass"
