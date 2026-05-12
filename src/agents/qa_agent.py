"""
QA Agent - Quality assurance and review
Reviews outputs from other agents for accuracy and quality.
"""
from typing import Dict, List, Optional
from src.agents.base_agent import BaseAgent, AgentResponse
from src.prompts import QA_AGENT_PROMPT

class QAAgent(BaseAgent):
    """
    Quality assurance agent for reviewing agent outputs.
    Capabilities:
    - Content review
    - Code review
    - Factual verification
    - Consistency checks
    - Improvement recommendations
    """

    def __init__(self, llm_provider: str = None):
        super().__init__(
            name="Quality Assurance",
            role="QA Specialist",
            goal="Ensure all outputs meet high standards of accuracy, completeness, and quality",
            backstory="You are a meticulous QA specialist with expertise in technical review, fact-checking, and quality standards. You catch issues others miss.",
            llm_provider=llm_provider
        )

    def execute(self, task: str, content: str, requirements: str = "") -> AgentResponse:
        """Execute QA review task."""
        self.monitor.start_task("qa", task)

        prompt_data = QA_AGENT_PROMPT.format(
            task=task,
            content=content,
            requirements=requirements
        )

        response = self._call_llm(prompt_data["user"], prompt_data["system"])

        self.store_memory("assistant", response.content, {
            "task": task,
            "content_length": len(content)
        })

        self.monitor.end_task("qa", response.success)
        return response

    def review_research(self, research_output: str, original_query: str) -> AgentResponse:
        """Review research output for accuracy."""
        return self.execute(
            f"Review research on: {original_query}",
            content=research_output,
            requirements="Verify facts, check source credibility, identify gaps"
        )

    def review_code(self, code: str, requirements: str = "") -> AgentResponse:
        """Review code output."""
        return self.execute(
            "Review code quality",
            content=code,
            requirements=requirements or "Check for bugs, security, performance, and best practices"
        )

    def review_writing(self, content: str, target_audience: str = "") -> AgentResponse:
        """Review written content."""
        return self.execute(
            f"Review written content for {target_audience}",
            content=content,
            requirements="Check clarity, grammar, structure, and audience appropriateness"
        )

    def batch_review(self, items: List[Dict]) -> List[AgentResponse]:
        """Review multiple items."""
        results = []
        for item in items:
            results.append(self.execute(
                item.get("task", "Review"),
                content=item.get("content", ""),
                requirements=item.get("requirements", "")
            ))
        return results
