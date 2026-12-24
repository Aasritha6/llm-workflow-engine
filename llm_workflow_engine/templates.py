"""Built-in workflows. Custom DAGs can also be posted to the API."""
from __future__ import annotations

from llm_workflow_engine.workflow import Step


def research_report(topic: str) -> list[Step]:
    return [
        Step("research", "researcher", f"Research: {topic}"),
        Step("draft", "writer", f"Write a short technical report on: {topic}", ["research"]),
        Step("review", "reviewer", "Review the report against the research notes.", ["research", "draft"], reviews="draft"),
    ]


def build_feature(spec: str) -> list[Step]:
    # research fans out to code and docs in parallel; review waits for both.
    return [
        Step("research", "researcher", f"Find relevant background for: {spec}"),
        Step("code", "coder", f"Implement: {spec}", ["research"]),
        Step("docs", "writer", f"Write a README section for: {spec}", ["research"]),
        Step("review", "reviewer", "Review the code and check the docs match it.", ["code", "docs"], reviews="code"),
    ]


def compare(topic_a: str, topic_b: str) -> list[Step]:
    # two independent research branches merged by the writer.
    return [
        Step("research_a", "researcher", f"Research: {topic_a}"),
        Step("research_b", "researcher", f"Research: {topic_b}"),
        Step("compare", "writer", f"Compare {topic_a} and {topic_b} in a table plus a short verdict.", ["research_a", "research_b"]),
        Step("review", "reviewer", "Check the comparison is supported by both research notes.", ["research_a", "research_b", "compare"], reviews="compare"),
    ]


TEMPLATES = {
    "research_report": (research_report, ["topic"]),
    "build_feature": (build_feature, ["spec"]),
    "compare": (compare, ["topic_a", "topic_b"]),
}
