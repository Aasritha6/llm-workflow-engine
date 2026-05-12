"""
Unit Tests for AI Agents
Tests all agent types, memory, RAG, and workflows.
"""
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents import ResearchAgent, WriterAgent, CoderAgent, QAAgent, AgentResponse
from src.memory import ConversationMemory, VectorMemory, MemoryEntry
from src.rag import RAGSystem
from src.tools import CalculatorTool, WebSearchTool, DatabaseManager
from src.monitoring import PerformanceMonitor
from src.workflows import MultiAgentCrew, Task, TaskStatus

class TestResearchAgent:
    """Test research agent functionality."""

    def test_initialization(self):
        agent = ResearchAgent(llm_provider="mock", use_mock_tools=True)
        assert agent.name == "Research Analyst"
        assert agent.role == "Senior Research Analyst"
        assert agent.memory is not None

    def test_execute(self):
        agent = ResearchAgent(llm_provider="mock", use_mock_tools=True)
        result = agent.execute("Test research topic")
        assert isinstance(result, AgentResponse)
        assert result.success is True
        assert len(result.content) > 0
        assert result.latency_ms > 0

    def test_memory_storage(self):
        agent = ResearchAgent(llm_provider="mock", use_mock_tools=True)
        agent.execute("Test topic")
        history = agent.get_context(n_messages=5)
        assert len(history) > 0

class TestWriterAgent:
    """Test writer agent functionality."""

    def test_execute(self):
        agent = WriterAgent(llm_provider="mock")
        result = agent.execute("Write about AI")
        assert result.success is True
        assert len(result.content) > 0

    def test_write_documentation(self):
        agent = WriterAgent(llm_provider="mock")
        code = "def hello(): return 'world'"
        result = agent.write_documentation(code)
        assert result.success is True

class TestCoderAgent:
    """Test coder agent functionality."""

    def test_execute(self):
        agent = CoderAgent(llm_provider="mock")
        result = agent.execute("Create a calculator function")
        assert result.success is True
        assert "def" in result.content.lower() or "mock" in result.content.lower()

    def test_generate_function(self):
        agent = CoderAgent(llm_provider="mock")
        result = agent.generate_function("sort a list")
        assert result.success is True

class TestQAAgent:
    """Test QA agent functionality."""

    def test_execute(self):
        agent = QAAgent(llm_provider="mock")
        result = agent.execute("Review", content="Test content for review")
        assert result.success is True
        assert "review" in result.content.lower() or "mock" in result.content.lower()

    def test_review_code(self):
        agent = QAAgent(llm_provider="mock")
        result = agent.review_code("print('hello')")
        assert result.success is True

class TestMemory:
    """Test memory systems."""

    def test_conversation_memory(self):
        memory = ConversationMemory(db_path=":memory:")
        entry = MemoryEntry(
            session_id="test_session",
            agent_name="TestAgent",
            role="user",
            content="Hello"
        )
        memory_id = memory.add_memory(entry)
        assert memory_id is not None

        history = memory.get_conversation_history("test_session")
        assert len(history) == 1
        assert history[0].content == "Hello"

    def test_vector_memory(self):
        vm = VectorMemory(index_path="/tmp/test_faiss")
        vm.add("Artificial intelligence is transforming industries", 
               metadata={"topic": "AI"}, doc_id="doc1")

        results = vm.search("AI technology", top_k=1)
        assert len(results) > 0
        assert "artificial" in results[0]["text"].lower()

        # Cleanup
        import os
        for f in ["/tmp/test_faiss.faiss", "/tmp/test_faiss.pkl"]:
            if os.path.exists(f):
                os.remove(f)

class TestRAG:
    """Test RAG system."""

    def test_ingest_and_query(self):
        rag = RAGSystem()
        text = "Python is a programming language. It is used for web development, data science, and AI."
        chunks = rag.ingest_document(text, source="test")
        assert chunks > 0

        result = rag.query("What is Python used for?")
        assert "confidence" in result
        assert result["retrieved_chunks"] > 0

    def test_chunking(self):
        rag = RAGSystem(chunk_size=50, chunk_overlap=10)
        text = "This is sentence one. This is sentence two. This is sentence three."
        chunks = rag.chunk_text(text)
        assert len(chunks) > 0

class TestTools:
    """Test tool integrations."""

    def test_calculator(self):
        calc = CalculatorTool()
        result = calc.calculate("2 + 2")
        assert result.success is True
        assert result.data["result"] == 4

    def test_calculator_invalid(self):
        calc = CalculatorTool()
        result = calc.calculate("2 + import os")
        assert result.success is False

    def test_web_search_mock(self):
        search = WebSearchTool(use_mock=True)
        result = search.search("artificial intelligence")
        assert result.success is True
        assert "mock" in result.source or "serpapi" in result.source

    def test_database_manager(self):
        db = DatabaseManager(db_path=":memory:")
        db.log_execution("test_agent", "test_task", "completed", result="ok")
        logs = db.get_logs(limit=10)
        assert len(logs) == 1
        assert logs[0]["agent_name"] == "test_agent"

class TestMonitoring:
    """Test performance monitoring."""

    def test_monitor_stats(self):
        monitor = PerformanceMonitor()
        monitor.start_task("test", "task1")
        monitor.end_task("test", success=True)
        stats = monitor.get_stats()
        assert "uptime_seconds" in stats

    def test_recommendations(self):
        monitor = PerformanceMonitor()
        recs = monitor.get_optimization_recommendations()
        assert isinstance(recs, list)
        assert len(recs) > 0

class TestWorkflows:
    """Test multi-agent workflows."""

    def test_workflow_creation(self):
        crew = MultiAgentCrew(llm_provider="mock")
        tasks = crew.create_workflow("research_report", topic="AI")
        assert len(tasks) == 3  # research -> write -> qa
        assert tasks[0].agent_type == "research"
        assert tasks[1].agent_type == "writer"
        assert tasks[2].agent_type == "qa"

    def test_workflow_execution(self):
        crew = MultiAgentCrew(llm_provider="mock")
        tasks = crew.create_workflow("content_creation", topic="Test")
        result = crew.execute_workflow(tasks)
        assert result.success is True
        assert result.execution_time_ms > 0
        assert len(result.final_output) > 0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
