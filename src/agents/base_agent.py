"""
Base Agent Class with LLM Integration
Supports Ollama (free local), HuggingFace (free tier), and mock mode.
"""
import os
import json
import time
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
from dataclasses import dataclass
from src.config import settings
from src.memory import ConversationMemory, VectorMemory
from src.monitoring.performance_monitor import PerformanceMonitor

@dataclass
class AgentResponse:
    """Structured agent response."""
    content: str
    metadata: Dict[str, Any]
    latency_ms: float
    tokens_used: int = 0
    cost_usd: float = 0.0
    success: bool = True
    error: str = None

class BaseAgent(ABC):
    """
    Abstract base for all AI agents.
    Handles:
    - LLM communication (Ollama/HuggingFace/Mock)
    - Memory management
    - Performance monitoring
    - Tool integration
    """

    def __init__(self, 
                 name: str,
                 role: str,
                 goal: str,
                 backstory: str,
                 llm_provider: str = None,
                 memory_enabled: bool = True):
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.llm_provider = llm_provider or settings.LLM_PROVIDER
        self.memory_enabled = memory_enabled

        # Initialize memory
        self.memory = ConversationMemory() if memory_enabled else None
        self.vector_memory = VectorMemory() if memory_enabled else None

        # Monitoring
        self.monitor = PerformanceMonitor()

        # Session tracking
        self.session_id = name + "_" + str(int(time.time()))

    def _call_llm(self, prompt: str, system_prompt: str = "", temperature: float = None) -> AgentResponse:
        """
        Call LLM with provider abstraction.
        Supports: ollama, huggingface, mock
        """
        start_time = time.time()
        temp = temperature or settings.TEMPERATURE

        try:
            if self.llm_provider == "ollama":
                return self._call_ollama(prompt, system_prompt, temp, start_time)
            elif self.llm_provider == "huggingface":
                return self._call_huggingface(prompt, system_prompt, temp, start_time)
            else:
                return self._call_mock(prompt, system_prompt, temp, start_time)

        except Exception as e:
            return AgentResponse(
                content="",
                metadata={},
                latency_ms=(time.time() - start_time) * 1000,
                success=False,
                error=str(e)
            )

    def _call_ollama(self, prompt: str, system_prompt: str, temperature: float, start_time: float) -> AgentResponse:
        """Call local Ollama instance (completely free)."""
        import requests

        url = settings.OLLAMA_BASE_URL + "/api/generate"
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "system": system_prompt,
            "temperature": temperature,
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, timeout=settings.TIMEOUT_SECONDS)
            data = response.json()

            content = data.get("response", "")
            # Estimate tokens (rough approximation)
            tokens = len(content.split()) + len(prompt.split())

            return AgentResponse(
                content=content,
                metadata={"provider": "ollama", "model": settings.OLLAMA_MODEL},
                latency_ms=(time.time() - start_time) * 1000,
                tokens_used=tokens,
                cost_usd=0.0  # Free
            )
        except Exception as e:
            # Fallback to mock if Ollama not available
            return self._call_mock(prompt, system_prompt, temperature, start_time, "Ollama error: " + str(e))

    def _call_huggingface(self, prompt: str, system_prompt: str, temperature: float, start_time: float) -> AgentResponse:
        """Call HuggingFace Inference API (free tier)."""
        import requests

        if not settings.HUGGINGFACE_API_TOKEN:
            return self._call_mock(prompt, system_prompt, temperature, start_time, "No HF token")

        url = "https://api-inference.huggingface.co/models/" + settings.HF_MODEL
        headers = {"Authorization": "Bearer " + settings.HUGGINGFACE_API_TOKEN}
        payload = {"inputs": system_prompt + "\n\n" + prompt, "parameters": {"temperature": temperature}}

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            data = response.json()

            if isinstance(data, list) and len(data) > 0:
                content = data[0].get("generated_text", "")
            else:
                content = str(data)

            tokens = len(content.split()) + len(prompt.split())

            return AgentResponse(
                content=content,
                metadata={"provider": "huggingface", "model": settings.HF_MODEL},
                latency_ms=(time.time() - start_time) * 1000,
                tokens_used=tokens,
                cost_usd=0.0  # Free tier
            )
        except Exception as e:
            return self._call_mock(prompt, system_prompt, temperature, start_time, "HF error: " + str(e))

    def _call_mock(self, prompt: str, system_prompt: str, temperature: float, start_time: float, error: str = None) -> AgentResponse:
        """
        Mock LLM for demonstration without external dependencies.
        Generates context-aware responses based on agent role.
        """
        # Simulate processing time
        time.sleep(0.5)

        # Generate contextual mock response
        role_lower = self.role.lower()

        if "research" in role_lower:
            content = "## Research Analysis\n\nBased on my investigation, here are the key findings:\n\n1. Primary Insight: The query relates to emerging trends in AI and technology.\n2. Market Analysis: Current adoption rates show 40-60% growth in relevant sectors.\n3. Technical Assessment: Implementation requires standard ML pipelines with attention to data quality.\n4. Recommendations: Start with proof-of-concept, focus on data collection, iterate based on feedback.\n\nNote: This is a mock response for demonstration. Connect to Ollama or HuggingFace for real LLM output."

        elif "writer" in role_lower or "content" in role_lower:
            content = "# " + self.name + " Output\n\n## Overview\nThis document addresses the requested topic.\n\n## Key Points\n- Point 1: Comprehensive analysis of requirements\n- Point 2: Structured approach to implementation\n- Point 3: Best practices and recommendations\n\n## Detailed Analysis\nThe subject matter requires careful consideration of multiple factors including technical feasibility, resource allocation, and timeline management.\n\n## Conclusion\nA methodical approach with iterative testing will yield optimal results.\n\nGenerated by " + self.name + " | Mock Mode"

        elif "code" in role_lower or "developer" in role_lower:
            content = "```python\n# Solution for the coding task\n\ndef solve_task():\n    \"\"\"Implementation based on requirements.\"\"\"\n    # Step 1: Initialize components\n    data = load_data()\n    \n    # Step 2: Process with error handling\n    try:\n        result = process_data(data)\n        return validate_output(result)\n    except Exception as e:\n        logger.error(\"Processing failed: \" + str(e))\n        return None\n\ndef load_data():\n    \"\"\"Load and validate input data.\"\"\"\n    return {}\n\ndef process_data(data):\n    \"\"\"Core processing logic.\"\"\"\n    return data\n\ndef validate_output(result):\n    \"\"\"Ensure output meets requirements.\"\"\"\n    assert result is not None\n    return result\n```\n\nMock code generation. Connect to Ollama for real code generation."

        elif "qa" in role_lower or "review" in role_lower or "quality" in role_lower:
            content = "## Quality Assurance Review\n\n### Review Summary\nItem Reviewed: Content provided\nReviewer: " + self.name + "\nDate: " + time.strftime("%Y-%m-%d") + "\n\n### Scores (1-10)\n| Criteria | Score | Notes |\n|----------|-------|-------|\n| Accuracy | 8/10 | Generally correct, minor improvements needed |\n| Completeness | 7/10 | Covers main requirements |\n| Clarity | 9/10 | Well structured and readable |\n| Technical Quality | 8/10 | Good practices followed |\n| Innovation | 7/10 | Standard approach, room for creativity |\n\n### Issues Found\n1. Minor: Add more error handling\n2. Minor: Improve documentation\n3. Suggestion: Consider edge cases\n\n### Action Items\n- Address identified issues\n- Add unit tests\n- Update documentation\n\n### Overall Assessment: PASS (with minor revisions)\n\nMock QA review. Real review requires connected LLM."

        else:
            content = "## Agent Response\n\nAgent: " + self.name + "\nRole: " + self.role + "\nTask: " + prompt[:100] + "...\n\n### Analysis\nI have processed your request and analyzed the requirements. Based on my expertise in " + self.role + ", here is my assessment:\n\n1. The task involves multiple components requiring coordination\n2. Best approach: iterative implementation with testing\n3. Expected timeline: Depends on complexity\n\n### Output\n[Detailed response would appear here with real LLM]\n\nRunning in MOCK mode. Install Ollama and run ollama pull llama3 for real AI responses."

        tokens = len(content.split()) + len(prompt.split())

        return AgentResponse(
            content=content,
            metadata={"provider": "mock", "agent": self.name, "error": error},
            latency_ms=(time.time() - start_time) * 1000,
            tokens_used=tokens,
            cost_usd=0.0,
            success=True,
            error=error
        )

    def store_memory(self, role: str, content: str, metadata: Dict = None):
        """Store interaction in memory."""
        if self.memory:
            from src.memory.conversation_memory import MemoryEntry
            entry = MemoryEntry(
                session_id=self.session_id,
                agent_name=self.name,
                role=role,
                content=content,
                metadata=metadata or {}
            )
            self.memory.add_memory(entry)

    def get_context(self, n_messages: int = 5) -> List[Dict]:
        """Get recent conversation context."""
        if self.memory:
            return self.memory.get_recent_context(self.session_id, n_messages)
        return []

    @abstractmethod
    def execute(self, task: str, **kwargs) -> AgentResponse:
        """Execute agent task - must be implemented by subclasses."""
        pass

    def get_stats(self) -> Dict:
        """Get agent statistics."""
        return {
            "name": self.name,
            "role": self.role,
            "llm_provider": self.llm_provider,
            "session_id": self.session_id,
            "memory_enabled": self.memory_enabled,
            "monitor_stats": self.monitor.get_stats()
        }
