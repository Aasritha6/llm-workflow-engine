#!/usr/bin/env python3
"""
Artify AI Agent Platform - Main Entry Point
Run this to start the interactive CLI or API server.
"""
import argparse
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.workflows import MultiAgentCrew
from src.agents import ResearchAgent, WriterAgent, CoderAgent, QAAgent
from src.rag import RAGSystem
from src.memory import ConversationMemory, VectorMemory
from src.tools import WebSearchTool, CalculatorTool
from src.monitoring import PerformanceMonitor
from src.config import settings

def print_banner():
    """Display welcome banner."""
    print("\n" + "="*65)
    print(" "*20 + "ARTIFY AI AGENT PLATFORM v1.0.0")
    print(" "*15 + "Multi-Agent AI System with RAG, Memory & Workflows")
    print("="*65 + "\n")

def interactive_mode():
    """Interactive CLI mode."""
    print_banner()
    print("Starting Interactive Mode...\n")
    print("Available commands:")
    print("  research <topic>     - Research a topic")
    print("  write <topic>        - Write content")
    print("  code <task>          - Generate code")
    print("  review <file>        - Review content")
    print("  workflow <type>      - Run multi-agent workflow")
    print("  rag <query>          - Query knowledge base")
    print("  ingest <file>        - Ingest document to RAG")
    print("  stats                - Show system statistics")
    print("  help                 - Show this help")
    print("  quit                 - Exit\n")

    # Initialize systems
    crew = MultiAgentCrew(llm_provider="mock")
    rag = RAGSystem()
    monitor = PerformanceMonitor()

    while True:
        try:
            command = input("artify> ").strip()
            if not command:
                continue

            parts = command.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "quit" or cmd == "exit":
                print("Goodbye!")
                break

            elif cmd == "help":
                print("Commands: research, write, code, review, workflow, rag, ingest, stats, help, quit")

            elif cmd == "stats":
                print("\nSystem Statistics:")
                print("  Monitor: " + str(monitor.get_stats()))
                print("  Crew: " + str(crew.get_stats()))
                print("  RAG: " + str(rag.get_stats()))

            elif cmd == "research":
                if not arg:
                    arg = input("Enter research topic: ")
                print("\nResearching: " + arg + "...")
                agent = ResearchAgent(llm_provider="mock", use_mock_tools=True)
                result = agent.execute(arg)
                print("\n" + "="*60)
                print(result.content)
                print("="*60)
                print("Latency: " + str(round(result.latency_ms, 0)) + "ms | Tokens: " + str(result.tokens_used))

            elif cmd == "write":
                if not arg:
                    arg = input("Enter writing topic: ")
                print("\nWriting about: " + arg + "...")
                agent = WriterAgent(llm_provider="mock")
                result = agent.execute(arg)
                print("\n" + "="*60)
                print(result.content)
                print("="*60)

            elif cmd == "code":
                if not arg:
                    arg = input("Enter coding task: ")
                print("\nCoding: " + arg + "...")
                agent = CoderAgent(llm_provider="mock")
                result = agent.execute(arg)
                print("\n" + "="*60)
                print(result.content)
                print("="*60)

            elif cmd == "review":
                if not arg:
                    arg = input("Enter content to review: ")
                print("\nReviewing content...")
                agent = QAAgent(llm_provider="mock")
                result = agent.execute("Review content", content=arg)
                print("\n" + "="*60)
                print(result.content)
                print("="*60)

            elif cmd == "workflow":
                if not arg:
                    print("Workflow types: research_report, code_project, content_creation, full_stack")
                    arg = input("Enter workflow type: ")
                topic = input("Enter topic/project: ")
                print("\nRunning " + arg + " workflow...")
                tasks = crew.create_workflow(arg, topic=topic)
                result = crew.execute_workflow(tasks)
                print("\n" + "="*60)
                print(result.final_output)
                print("="*60)
                print("Execution time: " + str(round(result.execution_time_ms, 0)) + "ms | Success: " + str(result.success))

            elif cmd == "rag":
                if not arg:
                    arg = input("Enter RAG query: ")
                print("\nQuerying knowledge base...")
                result = rag.query(arg)
                print("\nConfidence: " + str(result["confidence"]))
                print("Sources: " + str(len(result["sources"])))
                print("Context:\n" + result["answer_context"][:1000] + "...")

            elif cmd == "ingest":
                if not arg:
                    arg = input("Enter text to ingest (or file path): ")
                if os.path.isfile(arg):
                    chunks = rag.ingest_file(arg)
                else:
                    chunks = rag.ingest_document(arg)
                print("Ingested " + str(chunks) + " chunks into knowledge base")

            else:
                print("Unknown command: " + cmd + ". Type 'help' for available commands.")

        except KeyboardInterrupt:
            print("\nUse 'quit' to exit.")
        except Exception as e:
            print("Error: " + str(e))

def demo_mode():
    """Run a full demonstration of all features."""
    print_banner()
    print("Running Full System Demo...\n")

    crew = MultiAgentCrew(llm_provider="mock")

    # Demo 1: Single Agent Research
    print("=" * 60)
    print("DEMO 1: Single Agent - Research")
    print("=" * 60)
    research_agent = ResearchAgent(llm_provider="mock", use_mock_tools=True)
    result = research_agent.execute("Latest trends in AI agent development")
    print(result.content[:800] + "...\n")

    # Demo 2: Multi-Agent Workflow
    print("=" * 60)
    print("DEMO 2: Multi-Agent Workflow - Research Report")
    print("=" * 60)
    tasks = crew.create_workflow("research_report", topic="AI in Healthcare")
    workflow_result = crew.execute_workflow(tasks)
    print("Workflow completed in " + str(round(workflow_result.execution_time_ms, 0)) + "ms")
    print("Tasks: " + str(workflow_result.metrics["total_tasks"]) + ", Success: " + str(workflow_result.metrics["completed"]))
    print(workflow_result.final_output[:1000] + "...\n")

    # Demo 3: RAG System
    print("=" * 60)
    print("DEMO 3: RAG - Retrieval Augmented Generation")
    print("=" * 60)
    rag = RAGSystem()
    sample_doc = """
    Artificial Intelligence (AI) is transforming healthcare through improved diagnostics,
    personalized medicine, and operational efficiency. Machine learning algorithms can
    analyze medical images with accuracy comparable to human experts. Natural language
    processing helps extract insights from clinical notes. Predictive analytics enables
    early disease detection and prevention strategies.
    """
    rag.ingest_document(sample_doc, source="healthcare_ai")
    rag_result = rag.query("How is AI used in healthcare?")
    print("RAG Query Result:")
    print("  Confidence: " + str(rag_result["confidence"]))
    print("  Retrieved " + str(rag_result["retrieved_chunks"]) + " chunks")
    print("  Context preview: " + rag_result["answer_context"][:500] + "...\n")

    # Demo 4: Memory System
    print("=" * 60)
    print("DEMO 4: Memory & Conversation Tracking")
    print("=" * 60)
    memory = ConversationMemory()
    from src.memory.conversation_memory import MemoryEntry
    memory.add_memory(MemoryEntry(
        session_id="demo_session",
        agent_name="ResearchAgent",
        role="user",
        content="What are the latest AI trends?",
        importance_score=0.8
    ))
    memory.add_memory(MemoryEntry(
        session_id="demo_session",
        agent_name="ResearchAgent",
        role="assistant",
        content="AI trends include multi-agent systems, RAG, and local LLMs...",
        importance_score=0.9
    ))
    history = memory.get_conversation_history("demo_session")
    print("Stored " + str(len(history)) + " memory entries")
    print("Memory stats: " + str(memory.get_stats()) + "\n")

    # Demo 5: Monitoring
    print("=" * 60)
    print("DEMO 5: Performance Monitoring")
    print("=" * 60)
    monitor = PerformanceMonitor()
    print("System stats: " + str(monitor.get_stats()))
    print("Recommendations: " + str(monitor.get_optimization_recommendations()) + "\n")

    print("=" * 60)
    print("DEMO COMPLETE - All systems operational!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Install Ollama: curl -fsSL https://ollama.com/install.sh | sh")
    print("  2. Pull model: ollama pull llama3")
    print("  3. Run API: python main.py --api")
    print("  4. Or interactive: python main.py --interactive")

def main():
    parser = argparse.ArgumentParser(description="Artify AI Agent Platform")
    parser.add_argument("--interactive", "-i", action="store_true", help="Run interactive CLI mode")
    parser.add_argument("--demo", "-d", action="store_true", help="Run full system demo")
    parser.add_argument("--api", "-a", action="store_true", help="Start API server")
    parser.add_argument("--port", type=int, default=8000, help="API port (default: 8000)")

    args = parser.parse_args()

    if args.api:
        print_banner()
        print("Starting API server on port " + str(args.port) + "...")
        print("Frontend available at: http://localhost:" + str(args.port))
        import uvicorn
        uvicorn.run("src.api.fastapi_app:app", host="0.0.0.0", port=args.port, reload=True)
    elif args.demo:
        demo_mode()
    else:
        interactive_mode()

if __name__ == "__main__":
    main()
