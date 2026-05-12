# Artify AI Agent Platform - Architecture Documentation

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                      API Layer (FastAPI)                         │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
│  │  /research  │ │   /write    │ │   /code     │ │    /qa      │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │              /workflows/execute (Multi-Agent)                │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                   Workflow Orchestration                         │
│              (MultiAgentCrew - CrewAI-style)                     │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐│
│  │ Research │───>│  Writer  │───>│   Coder  │───>│    QA    ││
│  │  Agent   │    │  Agent   │    │  Agent   │    │  Agent   ││
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘│
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                      Agent Core Layer                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │   Prompt    │  │   Memory    │  │    LLM Abstraction      │ │
│  │ Engineering │  │  (SQLite +  │  │  ┌─────┐ ┌─────┐      │ │
│  │  (COT/TOT)  │  │   FAISS)    │  │  │Ollam│ │Mock │      │ │
│  └─────────────┘  └─────────────┘  │  │ a   │ │Mode │      │ │
│                                    │  └─────┘ └─────┘      │ │
│  ┌─────────────┐  ┌─────────────┐  └─────────────────────────┘ │
│  │    RAG      │  │   Tools     │                                │
│  │  (FAISS +  │  │ ┌─────────┐ │                                │
│  │Embeddings)  │  │ │WebSearch│ │                                │
│  └─────────────┘  │ │News API │ │                                │
│                   │ │Weather  │ │                                │
│                   │ │Calc     │ │                                │
│                   │ └─────────┘ │                                │
│                   └─────────────┘                                │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                    Monitoring & Storage                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │ Performance │  │   SQLite    │  │    File System          │ │
│  │  Monitor    │  │   Database  │  │    (Safe Operations)    │ │
│  │ (Latency,   │  │  (Logs, KB, │  │                         │ │
│  │  Cost, Mem) │  │  Memory)    │  │                         │ │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Agent Layer (src/agents/)
- **BaseAgent**: Abstract base with LLM provider abstraction
- **ResearchAgent**: Multi-source research with web search, news, RAG
- **WriterAgent**: Content creation with style adaptation
- **CoderAgent**: Code generation, review, and execution
- **QAAgent**: Quality assurance and review

### 2. Memory Systems (src/memory/)
- **ConversationMemory**: SQLite-backed conversation history with importance scoring
- **VectorMemory**: FAISS semantic search with sentence transformers

### 3. RAG System (src/rag/)
- Document chunking with overlap preservation
- FAISS indexing with cosine similarity
- Context assembly with source attribution

### 4. Tools (src/tools/)
- **API Tools**: Web search, news, weather, calculator (with mock fallbacks)
- **Database Tools**: SQLite manager for logs and knowledge base
- **External Tools**: Safe file system and code execution

### 5. Workflows (src/workflows/)
- MultiAgentCrew orchestrates agent collaboration
- Dependency resolution with topological execution
- Automatic retry logic and quality gates

### 6. Monitoring (src/monitoring/)
- Real-time latency, cost, and resource tracking
- Optimization recommendations
- Exportable metrics

## Data Flow

```
User Request -> API -> Workflow Engine -> Agent Selection -> 
Tool Integration -> LLM Call -> Memory Storage -> Response
                                    |
                              RAG Query (if needed)
```

## Technology Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| LLM | Ollama (local) / HuggingFace (free) | $0 |
| Embeddings | sentence-transformers | $0 |
| Vector DB | FAISS | $0 |
| Database | SQLite | $0 |
| API Framework | FastAPI | $0 |
| Monitoring | Custom + psutil | $0 |
| Total | | **$0** |
