"""
Writer Agent - Content creation and documentation
Produces technical documentation, reports, and creative content.
"""
from typing import Dict, Optional
from src.agents.base_agent import BaseAgent, AgentResponse
from src.prompts import WRITER_AGENT_PROMPT
from src.tools import FileSystemTool

class WriterAgent(BaseAgent):
    """
    Specialized writer agent for content creation.
    Capabilities:
    - Technical documentation
    - Blog posts and articles
    - Report generation
    - Code documentation
    """

    def __init__(self, llm_provider: str = None):
        super().__init__(
            name="Technical Writer",
            role="Senior Technical Writer",
            goal="Create clear, engaging, and accurate content for technical and business audiences",
            backstory="You are a seasoned technical writer with expertise in software documentation, API docs, and technical blogs. You make complex topics accessible.",
            llm_provider=llm_provider
        )
        self.file_tool = FileSystemTool()

    def execute(self, task: str, research_input: str = "", audience: str = "technical",
                style_guide: str = "markdown", word_count: int = 500) -> AgentResponse:
        """Execute writing task with research integration."""
        self.monitor.start_task("writing", task)

        prompt_data = WRITER_AGENT_PROMPT.format(
            task=task,
            research_input=research_input,
            audience=audience,
            style_guide=style_guide,
            word_count=word_count
        )

        response = self._call_llm(prompt_data["user"], prompt_data["system"])

        self.store_memory("assistant", response.content, {
            "task": task,
            "audience": audience,
            "style": style_guide
        })

        self.monitor.end_task("writing", response.success)
        return response

    def write_documentation(self, code: str, language: str = "python") -> AgentResponse:
        """Generate code documentation."""
        task = "Write comprehensive documentation for the following " + language + " code:\n\n```" + language + "\n" + code + "\n```"
        return self.execute(task, audience="developers", style_guide="technical", word_count=300)

    def write_report(self, title: str, sections: Dict[str, str]) -> AgentResponse:
        """Generate structured report from sections."""
        content = "\n\n".join(["## " + k + "\n\n" + v for k, v in sections.items()])
        task = "Compile a professional report titled '" + title + "' from the following sections:\n\n" + content
        return self.execute(task, audience="executive", style_guide="formal", word_count=1000)

    def save_to_file(self, content: str, filename: str) -> Dict:
        """Save generated content to file."""
        return self.file_tool.write_file(filename, content)
