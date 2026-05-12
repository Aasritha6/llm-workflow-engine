# Helix AI Agent Platform

A production-grade **Multi-Agent AI System** featuring RAG, vector memory, multi-agent workflows, and a React dashboard — all running locally with zero cloud costs.

---

## What It Does

This platform orchestrates multiple specialized AI agents that collaborate on complex tasks. A research agent gathers information, a writer agent produces content, a coder agent generates code, and a QA agent reviews everything — all coordinated through a workflow engine with shared memory and a knowledge base.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│              React + TypeScript Dashboard                 │
│        (dark theme, live charts, workflow builder)        │
├──────────────────────────────────────────────────────────┤
│                   FastAPI REST API                        │
├──────────────────────────────────────────────────────────┤
│             Multi-Agent Workflow Engine                   │
│  ┌───────────┐  ┌──────────┐  ┌─────────┐  ┌─────────┐ │
│  │ Research  │→ │  Writer  │→ │  Coder  │→ │   QA    │ │
│  └───────────┘  └──────────┘  └─────────┘  └─────────┘ │
├──────────────────────────────────────────────────────────┤
│   FAISS RAG   │  SQLite Memory  │  Tools  │  Monitoring  │
└──────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React 18, TypeScript, Tailwind CSS, Vite |
| Vector Search | FAISS + sentence-transformers |
| Database | SQLite + SQLAlchemy |
| LLM Support | Ollama (local), HuggingFace API, mock mode |
| Monitoring | psutil + custom performance tracker |
| Charts | Recharts |
| Animations | Framer Motion |

---

## Quick Start

### 1. Clone and install Python dependencies

```bash
git clone https://github.com/your-username/artify-ai-agent-platform.git
cd artify-ai-agent-platform
pip install -r requirements.txt
```

### 2. Build the frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Start the server

```bash
python main.py --api
```

Open `http://localhost:8000` — the dashboard and API are both served from here.

---

## LLM Options

The platform runs in **mock mode by default** (no setup needed). To use a real LLM:

**Option 1 — Ollama (free, local)**
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3
ollama serve
```

**Option 2 — HuggingFace (free API tier)**
```bash
# Add to .env
HUGGINGFACE_API_TOKEN=your_token_here
```

---

## Other Modes

```bash
# Interactive CLI
python main.py --interactive

# Full system demo (no setup needed)
python main.py --demo

# Custom port
python main.py --api --port 9000
```

---

## API Reference

All endpoints are prefixed with `/api/`.

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/stats` | GET | System-wide metrics |
| `/api/agents/research` | POST | Run research agent |
| `/api/agents/write` | POST | Run writer agent |
| `/api/agents/code` | POST | Run coder agent |
| `/api/agents/qa` | POST | Run QA agent |
| `/api/workflows/execute` | POST | Run multi-agent workflow |
| `/api/rag/query` | POST | Query the knowledge base |
| `/api/rag/ingest` | POST | Add documents to knowledge base |
| `/api/logs` | GET | View execution logs |

### Example — Research Agent

```bash
curl -X POST http://localhost:8000/api/agents/research \
  -H "Content-Type: application/json" \
  -d '{"task": "Latest trends in AI agents", "llm_provider": "mock"}'
```

### Example — Multi-Agent Workflow

```bash
curl -X POST http://localhost:8000/api/workflows/execute \
  -H "Content-Type: application/json" \
  -d '{"workflow_type": "research_report", "topic": "AI in Healthcare"}'
```

Available workflow types: `research_report`, `code_project`, `content_creation`, `full_stack`

---

## Python SDK Usage

```python
# Single agent
from src.agents import ResearchAgent

agent = ResearchAgent(llm_provider="mock")
result = agent.execute("Trends in multi-agent systems")
print(result.content)

# Multi-agent workflow
from src.workflows import MultiAgentCrew

crew = MultiAgentCrew(llm_provider="mock")
tasks = crew.create_workflow("research_report", topic="AI in Healthcare")
result = crew.execute_workflow(tasks)
print(result.final_output)

# RAG — ingest and query
from src.rag import RAGSystem

rag = RAGSystem()
rag.ingest_document("AI is transforming healthcare...", source="medical_journal")
result = rag.query("How is AI used in healthcare?")
print(result["answer_context"])
```

---

## Project Structure

```
artify-ai-agent-platform/
├── src/
│   ├── agents/            # ResearchAgent, WriterAgent, CoderAgent, QAAgent
│   ├── workflows/         # Multi-agent orchestration engine
│   ├── rag/               # FAISS-based retrieval-augmented generation
│   ├── memory/            # Conversation memory + vector semantic memory
│   ├── tools/             # Web search, calculator, file system, database
│   ├── prompts/           # Chain-of-Thought and Tree-of-Thought templates
│   ├── monitoring/        # Latency, token, and cost tracking
│   ├── api/               # FastAPI app and route definitions
│   └── config/            # Settings and environment config
├── frontend/              # React + TypeScript dashboard
├── tests/                 # Test suite
├── docs/                  # Architecture, API reference, deployment guide
├── deploy/                # Dockerfile and docker-compose
├── data/                  # Sample knowledge base documents
├── main.py                # Entry point (CLI / API / demo)
└── requirements.txt
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Deployment

A `Dockerfile` and `docker-compose.yml` are included in the `deploy/` folder. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full instructions covering local Docker, AWS, GCP, and Azure.

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — system design and data flow
- [API Reference](docs/API_REFERENCE.md) — full endpoint documentation
- [Deployment](docs/DEPLOYMENT.md) — local, Docker, and cloud setup

---

## License

MIT — free for personal and commercial use.