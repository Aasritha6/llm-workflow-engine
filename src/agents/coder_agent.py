"""
Coder Agent - Software development and code generation
Generates, reviews, and optimizes code across multiple languages.
"""
from typing import Dict, Optional
from src.agents.base_agent import BaseAgent, AgentResponse
from src.prompts import CODE_AGENT_PROMPT
from src.tools import CodeExecutorTool, FileSystemTool

class CoderAgent(BaseAgent):
    """
    Specialized coding agent for software development tasks.
    Capabilities:
    - Code generation
    - Code review
    - Debugging assistance
    - Architecture design
    - Test generation
    """

    def __init__(self, llm_provider: str = None):
        super().__init__(
            name="Software Engineer",
            role="Senior Software Engineer",
            goal="Write clean, efficient, well-tested code following best practices",
            backstory="You are an experienced software engineer specializing in Python, AI/ML systems, and cloud architecture. You prioritize code quality and maintainability.",
            llm_provider=llm_provider
        )
        self.executor = CodeExecutorTool()
        self.file_tool = FileSystemTool()

    def execute(self, task: str, language: str = "python", requirements: str = "",
                existing_code: str = "") -> AgentResponse:
        """Execute coding task."""
        self.monitor.start_task("coding", task)

        prompt_data = CODE_AGENT_PROMPT.format(
            task=task,
            language=language,
            requirements=requirements,
            existing_code=existing_code
        )

        response = self._call_llm(prompt_data["user"], prompt_data["system"])

        self.store_memory("assistant", response.content, {
            "task": task,
            "language": language
        })

        self.monitor.end_task("coding", response.success)
        return response

    def generate_function(self, description: str, language: str = "python") -> AgentResponse:
        """Generate a single function."""
        return self.execute(
            "Create a function that: " + description,
            language=language,
            requirements="Include docstring, type hints, error handling, and unit tests"
        )

    def review_code(self, code: str, language: str = "python") -> AgentResponse:
        """Review code for quality and issues."""
        return self.execute(
            "Review this " + language + " code:\n\n```" + language + "\n" + code + "\n```",
            language=language,
            requirements="Check for bugs, security issues, performance problems, and style violations"
        )

    def debug_code(self, code: str, error_message: str, language: str = "python") -> AgentResponse:
        """Debug code with error context."""
        return self.execute(
            "Debug this " + language + " code. Error: " + error_message + "\n\n```" + language + "\n" + code + "\n```",
            language=language,
            requirements="Identify root cause, provide fixed code, and explain the fix"
        )

    def run_code(self, code: str, language: str = "python") -> Dict:
        """Execute generated code safely."""
        if language == "python":
            return self.executor.execute_python(code)
        return {"success": False, "error": "Execution for " + language + " not supported"}

    def save_code(self, code: str, filename: str) -> Dict:
        """Save code to file."""
        return self.file_tool.write_file(filename, code)
