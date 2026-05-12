"""
Research Agent - Gathers and analyzes information
Uses web search, news APIs, and RAG for comprehensive research.
"""
from typing import Dict, List, Optional
from src.agents.base_agent import BaseAgent, AgentResponse
from src.tools import WebSearchTool, NewsAPITool
from src.rag import RAGSystem
from src.prompts import RESEARCH_AGENT_PROMPT

class ResearchAgent(BaseAgent):
    """
    Specialized research agent with multi-source information gathering.
    Capabilities:
    - Web search integration
    - News monitoring
    - RAG-based document analysis
    - Structured reporting
    """

    def __init__(self, llm_provider: str = None, use_mock_tools: bool = True):
        super().__init__(
            name="Research Analyst",
            role="Senior Research Analyst",
            goal="Gather comprehensive, accurate information and provide structured insights",
            backstory="You are an expert researcher with 10+ years of experience in technology, business, and science. You excel at finding reliable sources and synthesizing complex information.",
            llm_provider=llm_provider
        )

        # Initialize tools
        self.web_search = WebSearchTool(use_mock=use_mock_tools)
        self.news_tool = NewsAPITool(use_mock=use_mock_tools)
        self.rag = RAGSystem()

        # Tool usage tracking
        self.tools_used = []

    def execute(self, task: str, context: str = "", use_rag: bool = True, use_web: bool = True) -> AgentResponse:
        """
        Execute research task.

        Workflow:
        1. Check RAG knowledge base
        2. Perform web search
        3. Gather news
        4. Synthesize with LLM
        """
        self.monitor.start_task("research", task)

        # Gather evidence
        evidence = {"rag_results": [], "web_results": [], "news_results": []}

        # 1. RAG Query
        if use_rag:
            rag_result = self.rag.query(task)
            evidence["rag_results"] = rag_result
            self.tools_used.append("rag")

        # 2. Web Search
        if use_web:
            web_result = self.web_search.search(task, num_results=5)
            if web_result.success:
                evidence["web_results"] = web_result.data
                self.tools_used.append("web_search")

        # 3. News
        news_result = self.news_tool.get_news(task, page_size=3)
        if news_result.success:
            evidence["news_results"] = news_result.data
            self.tools_used.append("news_api")

        # 4. Build prompt with evidence
        prompt_data = RESEARCH_AGENT_PROMPT.format(
            task=task,
            context=context,
            constraints="Use provided evidence. Cite sources. Be objective."
        )

        evidence_text = self._format_evidence(evidence)
        full_prompt = evidence_text + "\n\n" + prompt_data["user"]

        # 5. Call LLM
        response = self._call_llm(full_prompt, prompt_data["system"])

        # Store in memory
        self.store_memory("assistant", response.content, {
            "task": task,
            "tools_used": self.tools_used,
            "evidence_summary": {k: len(v) if isinstance(v, list) else "available" for k, v in evidence.items()}
        })

        self.monitor.end_task("research", response.success)

        # Add evidence metadata
        response.metadata["evidence"] = evidence
        response.metadata["tools_used"] = self.tools_used

        return response

    def _format_evidence(self, evidence: Dict) -> str:
        """Format evidence for LLM context."""
        parts = ["## Evidence Gathered"]

        if evidence["rag_results"]:
            parts.append("### From Knowledge Base:")
            parts.append(evidence["rag_results"].get("answer_context", "")[:1000])
            parts.append("")

        if evidence["web_results"]:
            parts.append("### From Web Search:")
            for i, result in enumerate(evidence["web_results"].get("results", [])[:3], 1):
                parts.append(str(i) + ". " + result.get("title", "") + ": " + result.get("snippet", ""))
            parts.append("")

        if evidence["news_results"]:
            parts.append("### Recent News:")
            for i, article in enumerate(evidence["news_results"].get("articles", [])[:2], 1):
                parts.append(str(i) + ". " + article.get("title", "") + ": " + article.get("description", ""))
            parts.append("")

        return "\n".join(parts)

    def deep_research(self, topic: str, depth: int = 3) -> List[AgentResponse]:
        """Multi-layered research with sub-topic exploration."""
        responses = []

        # Layer 1: Broad overview
        responses.append(self.execute("Overview of " + topic))

        # Layer 2: Key sub-topics
        sub_topics = [topic + " technology", topic + " market", topic + " future trends"]
        for sub in sub_topics[:depth]:
            responses.append(self.execute(sub))

        return responses
