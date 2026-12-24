import threading
import time

import pytest

from llm_workflow_engine.agents import Agent, AgentResult, build_agents, parse_verdict
from llm_workflow_engine.llm import LLM, Completion
from llm_workflow_engine.templates import build_feature, compare, research_report
from llm_workflow_engine.workflow import Engine, Step, WorkflowError, validate


def fake_completion(text: str) -> Completion:
    return Completion(text, "test", "test", 10, 5, 1.0, 0.0001)


class SlowAgent(Agent):
    """Sleeps, then records when it started so tests can check overlap."""

    def __init__(self, delay=0.2):
        self.delay = delay
        self.starts: dict[str, float] = {}

    def run(self, task, upstream):
        self.starts[task] = time.perf_counter()
        time.sleep(self.delay)
        return AgentResult(f"out:{task}|in:{','.join(sorted(upstream))}", fake_completion("x"))


class FlakyAgent(Agent):
    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0
        self.lock = threading.Lock()

    def run(self, task, upstream):
        with self.lock:
            self.calls += 1
            n = self.calls
        if n <= self.fail_times:
            raise TimeoutError("simulated timeout")
        return AgentResult("ok", fake_completion("ok"))


class ScriptedReviewer(Agent):
    def __init__(self, verdicts):
        self.verdicts = list(verdicts)

    def run(self, task, upstream):
        return AgentResult(f"notes\nVERDICT: {self.verdicts.pop(0)}", fake_completion("r"))


class RecordingAgent(Agent):
    """Returns v1, v2, ... and keeps the input of every call."""

    def __init__(self):
        self.calls: list[tuple[str, dict]] = []

    def run(self, task, upstream):
        self.calls.append((task, dict(upstream)))
        return AgentResult(f"{task} v{len(self.calls)}", fake_completion("x"))


def engine_with(agents, **kw):
    kw.setdefault("backoff_s", 0)
    return Engine(agents, **kw)


# -- validation --------------------------------------------------------------
AGENTS = {"a": None, "reviewer": None}


def test_rejects_cycle():
    steps = [Step("x", "a", "t", ["y"]), Step("y", "a", "t", ["x"])]
    with pytest.raises(WorkflowError, match="cycle"):
        validate(steps, AGENTS)


def test_rejects_unknown_dependency():
    with pytest.raises(WorkflowError, match="unknown step"):
        validate([Step("x", "a", "t", ["nope"])], AGENTS)


def test_rejects_unknown_agent():
    with pytest.raises(WorkflowError, match="unknown agent"):
        validate([Step("x", "ghost", "t")], AGENTS)


def test_rejects_duplicate_ids():
    with pytest.raises(WorkflowError, match="duplicate"):
        validate([Step("x", "a", "t"), Step("x", "a", "t")], AGENTS)


def test_review_must_depend_on_target():
    steps = [Step("w", "a", "t"), Step("r", "reviewer", "t", reviews="w")]
    with pytest.raises(WorkflowError, match="must depend"):
        validate(steps, AGENTS)


def test_topological_order():
    steps = [Step("c", "a", "t", ["a", "b"]), Step("b", "a", "t", ["a"]), Step("a", "a", "t")]
    order = validate(steps, AGENTS)
    assert order.index("a") < order.index("b") < order.index("c")


# -- execution ---------------------------------------------------------------
def test_independent_branches_run_in_parallel():
    agent = SlowAgent(delay=0.3)
    engine = engine_with({"a": agent})
    steps = [Step("root", "a", "root"), Step("left", "a", "left", ["root"]),
             Step("right", "a", "right", ["root"]), Step("join", "a", "join", ["left", "right"])]
    run = engine.execute(engine.new_run("t", steps))

    assert run.status == "done"
    assert abs(agent.starts["left"] - agent.starts["right"]) < 0.1
    # 3 levels deep, so ~0.9s; serial would be ~1.2s
    assert run.duration_ms < 1100


def test_durations_ignore_system_clock_changes(monkeypatch):
    # WSL and laptops waking from sleep correct the system clock by seconds at a time
    real_time, calls = time.time, []

    def jumping_clock():
        calls.append(1)
        return real_time() + 5 * len(calls)

    monkeypatch.setattr(time, "time", jumping_clock)
    engine = engine_with({"a": SlowAgent(delay=0)})
    run = engine.execute(engine.new_run("t", [Step("x", "a", "x")]))
    assert run.duration_ms < 1000
    assert run.steps["x"].duration_ms < 1000


def test_start_times_are_right_after_the_computer_slept(monkeypatch):
    # the monotonic clock stops during sleep, so afterwards the system clock is hours ahead of it
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + 8 * 3600)
    engine = engine_with({"a": SlowAgent(delay=0)})
    run = engine.execute(engine.new_run("t", [Step("x", "a", "x")]))
    assert run.steps["x"].started_at == pytest.approx(time.time(), abs=5)
    assert run.duration_ms < 1000


def test_step_receives_only_its_dependencies_outputs():
    engine = engine_with({"a": SlowAgent(delay=0)})
    steps = [Step("x", "a", "x"), Step("y", "a", "y"), Step("z", "a", "z", ["x"])]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["z"].output.endswith("in:x")


def test_retries_then_succeeds():
    agent = FlakyAgent(fail_times=2)
    engine = engine_with({"a": agent}, max_retries=2)
    run = engine.execute(engine.new_run("t", [Step("s", "a", "t")]))
    assert run.steps["s"].status == "done"
    assert run.steps["s"].attempts == 3


def test_failure_skips_downstream_but_not_siblings():
    agents = {"bad": FlakyAgent(fail_times=99), "a": SlowAgent(delay=0)}
    engine = engine_with(agents, max_retries=1)
    steps = [Step("broken", "bad", "t"), Step("after", "a", "t", ["broken"]),
             Step("after2", "a", "t", ["after"]), Step("sibling", "a", "t")]
    run = engine.execute(engine.new_run("t", steps))

    assert run.steps["broken"].status == "failed"
    assert "TimeoutError" in run.steps["broken"].error
    assert run.steps["after"].status == "skipped"
    assert run.steps["after2"].status == "skipped"
    assert run.steps["sibling"].status == "done"
    assert run.status == "partial"


def test_review_gate_revises_once():
    writer = SlowAgent(delay=0)
    reviewer = ScriptedReviewer(["REVISE", "PASS"])
    engine = engine_with({"a": writer, "reviewer": reviewer})
    steps = [Step("draft", "a", "draft"), Step("review", "reviewer", "check", ["draft"], reviews="draft")]
    run = engine.execute(engine.new_run("t", steps))

    assert run.steps["draft"].revisions == 1
    assert run.steps["review"].output.endswith("PASS")
    assert run.status == "done"


def test_review_gate_is_capped():
    reviewer = ScriptedReviewer(["REVISE"] * 5)
    engine = engine_with({"a": SlowAgent(delay=0), "reviewer": reviewer}, max_revisions=2)
    steps = [Step("draft", "a", "d"), Step("review", "reviewer", "c", ["draft"], reviews="draft")]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["draft"].revisions == 2


def test_second_revise_ends_as_needs_review():
    agents = {"a": RecordingAgent(), "reviewer": ScriptedReviewer(["REVISE", "REVISE"])}
    engine = engine_with(agents)
    steps = [Step("draft", "a", "d"), Step("review", "reviewer", "c", ["draft"], reviews="draft")]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["review"].status == "needs_review"
    assert run.steps["draft"].status == "done"
    assert run.status == "needs_review"


class FixedReviewer(Agent):
    def __init__(self, text, truncated=False):
        self.text, self.truncated = text, truncated

    def run(self, task, upstream):
        completion = fake_completion(self.text)
        completion.truncated = self.truncated
        return AgentResult(self.text, completion)


@pytest.mark.parametrize("reviewer", [FixedReviewer("looks fine to me"), FixedReviewer("VERDICT: PASS", truncated=True)])
def test_unclear_or_cut_off_review_ends_as_needs_review(reviewer):
    engine = engine_with({"a": RecordingAgent(), "reviewer": reviewer})
    steps = [Step("draft", "a", "d"), Step("review", "reviewer", "c", ["draft"], reviews="draft")]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["review"].status == "needs_review"
    assert run.status == "needs_review"
    assert run.steps["draft"].revisions == 0  # there is no clear request to act on


def test_steps_after_a_needs_review_step_still_run():
    agents = {"a": RecordingAgent(), "reviewer": ScriptedReviewer(["REVISE", "REVISE"])}
    engine = engine_with(agents)
    steps = [Step("draft", "a", "d"), Step("review", "reviewer", "c", ["draft"], reviews="draft"),
             Step("after", "a", "after", ["review"])]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["after"].status == "done"
    assert run.status == "needs_review"


def test_reviser_sees_its_previous_draft_and_the_review():
    writer = RecordingAgent()
    engine = engine_with({"a": writer, "reviewer": ScriptedReviewer(["REVISE", "PASS"])})
    steps = [Step("draft", "a", "write it"), Step("review", "reviewer", "c", ["draft"], reviews="draft")]
    engine.execute(engine.new_run("t", steps))

    task, upstream = writer.calls[1]
    assert task == "write it"  # unchanged, so a researcher still searches for the original question
    assert "write it v1" in upstream.values()
    assert any("VERDICT: REVISE" in text for text in upstream.values())


def test_steps_using_a_draft_wait_for_its_review():
    writer, publisher = RecordingAgent(), RecordingAgent()
    agents = {"a": writer, "p": publisher, "reviewer": ScriptedReviewer(["REVISE", "PASS"])}
    engine = engine_with(agents)
    steps = [Step("draft", "a", "draft"), Step("review", "reviewer", "c", ["draft"], reviews="draft"),
             Step("publish", "p", "publish", ["draft"])]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["draft"].output == "draft v2"
    assert publisher.calls == [("publish", {"draft": "draft v2"})]


def test_waiting_step_still_runs_if_the_review_itself_fails():
    agents = {"a": RecordingAgent(), "reviewer": FlakyAgent(fail_times=99)}
    engine = engine_with(agents, max_retries=0)
    steps = [Step("draft", "a", "draft"), Step("review", "reviewer", "c", ["draft"], reviews="draft"),
             Step("publish", "a", "publish", ["draft"])]
    run = engine.execute(engine.new_run("t", steps))
    assert run.steps["review"].status == "failed"
    assert run.steps["publish"].status == "done"
    assert run.status == "partial"


def test_rejects_a_step_between_a_draft_and_its_review():
    # summary would have to wait for the review, and the review for summary
    steps = [Step("draft", "a", "t"), Step("summary", "a", "t", ["draft"]),
             Step("review", "reviewer", "t", ["draft", "summary"], reviews="draft")]
    with pytest.raises(WorkflowError, match="waits for that review"):
        validate(steps, AGENTS)


def test_rejects_two_reviewers_for_one_step():
    steps = [Step("draft", "a", "t"), Step("r1", "reviewer", "t", ["draft"], reviews="draft"),
             Step("r2", "reviewer", "t", ["draft"], reviews="draft")]
    with pytest.raises(WorkflowError, match="more than one"):
        validate(steps, AGENTS)


def test_usage_is_summed_across_attempts_and_steps():
    engine = engine_with({"a": SlowAgent(delay=0)})
    run = engine.execute(engine.new_run("t", [Step("x", "a", "x"), Step("y", "a", "y", ["x"])]))
    assert run.totals()["prompt_tokens"] == 20
    assert run.totals()["completion_tokens"] == 10


def test_parse_verdict():
    assert parse_verdict("blah\nVERDICT: REVISE") == "revise"
    assert parse_verdict("verdict: pass") == "pass"


@pytest.mark.parametrize("text", [
    "", "no verdict line", "VERDICT:", "VERDICT: NOT PASS", "Final verdict: FAIL", "VERDICT: PASS or REVISE",
    "VERDICT: PASS once the numbers are fixed", "VERDICT: PASS\nFinal verdict: FAIL",
])
def test_unclear_verdict_is_never_a_pass(text):
    assert parse_verdict(text) == "unclear"


@pytest.mark.parametrize("text, verdict", [
    ("**VERDICT:** REVISE", "revise"),
    ("VERDICT: **REVISE**", "revise"),
    ("**VERDICT: REVISE**", "revise"),
    ("## Verdict: `REVISE`", "revise"),
    ("I first thought VERDICT: PASS\nbut the numbers are wrong.\nVERDICT: REVISE", "revise"),
    ("VERDICT - REVISE", "revise"),
    ('VERDICT: "REVISE"', "revise"),
    ("VERDICT: [REVISE]", "revise"),
    ("VERDICT: REVISE, the numbers are wrong", "revise"),
    ("**VERDICT: PASS.**", "pass"),
    ("VERDICT: REVISE would be too harsh.\n**VERDICT:** PASS", "pass"),
])
def test_parse_verdict_with_markdown_and_repeats(text, verdict):
    assert parse_verdict(text) == verdict


@pytest.mark.parametrize("steps", [research_report("x"), build_feature("x"), compare("a", "b")])
def test_templates_are_valid(steps):
    validate(steps, build_agents(LLM("mock"), kb=None))


def test_templates_run_end_to_end_with_mock_llm(kb):
    engine = engine_with(build_agents(LLM("mock"), kb))
    run = engine.execute(engine.new_run("build_feature", build_feature("search in a FAISS index")))
    assert run.status == "done"
    # the mock reports how much upstream context it got; code and docs both got research
    assert "Received 0 chars" not in run.steps["code"].output
    assert run.steps["research"].sources, "researcher should cite the knowledge base"
