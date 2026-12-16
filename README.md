# Helix

A small multi-agent workflow engine. You describe a job as a graph of steps
(research → code and docs in parallel → review), and Helix runs it: independent
steps run at the same time, each step gets only the output it depends on, failed
calls are retried, and a reviewer can send work back for one revision. Every step's
tokens, cost and latency are recorded and shown in a dashboard.

![tests](https://github.com/Aasritha6/Helix-AI/actions/workflows/ci.yml/badge.svg)

## Agents

| agent      | does                                                          |
|------------|---------------------------------------------------------------|
| researcher | searches the knowledge base (FAISS) and answers with sources  |
| writer     | turns earlier output into markdown                            |
| coder      | writes a small Python solution with tests                     |
| reviewer   | lists problems and ends with `VERDICT: PASS` or `REVISE`       |

## How a run works (`helix/workflow.py`)

1. **Validate** the graph: unknown agents, missing dependencies, duplicate ids and
   cycles are rejected up front. Cycle detection is Kahn's algorithm.
2. **Schedule**: every step whose dependencies are done goes into a thread pool.
   LLM calls spend their time waiting on the network, so threads are enough.
   In the `compare` workflow the two research branches overlap, which is why wall
   time is lower than the summed LLM time.
3. **Retry** a failing step with exponential backoff (1 s, 2 s). If it still fails,
   everything downstream is marked `skipped` and unrelated branches keep going.
4. **Review gate**: a reviewer step can name the step it `reviews`. On `REVISE`,
   that step is re-run with the review attached, then reviewed again. Capped at one
   revision so two agents can't loop.

Built-in workflows (`helix/templates.py`):

```
research_report   research -> draft -> review
build_feature     research -> {code, docs} -> review
compare           {research_a, research_b} -> compare -> review
```

Or post your own graph:

```json
{"steps": [
  {"id": "r", "agent": "researcher", "task": "How do I pick a RAG chunk size?"},
  {"id": "w", "agent": "writer", "task": "One-page guide", "depends_on": ["r"]},
  {"id": "v", "agent": "reviewer", "task": "Check it", "depends_on": ["r", "w"], "reviews": "w"}
]}
```

## Knowledge base (`helix/rag.py`)

Sentence-based chunks (≤600 chars, one sentence of overlap) → `all-MiniLM-L6-v2`
embeddings → FAISS `IndexFlatIP` on normalised vectors (inner product = cosine).
Results below a similarity threshold are dropped so the researcher says "not covered"
instead of answering from unrelated text. The index is saved to disk; re-adding a
source replaces it. Four notes on RAG, vector DBs, multi-agent design and LLM cost
are bundled in `data/knowledge/` and indexed on first start.

## Running

```bash
pip install -r requirements.txt
cp .env.example .env          # add GROQ_API_KEY, or use Ollama, or leave empty for the mock

uvicorn helix.api:app --port 8000
streamlit run ui/dashboard.py

# or straight from the terminal
python -m helix compare topic_a=FAISS topic_b=Weaviate
```

Providers: **Groq** (`llama-3.3-70b-versatile`, token usage and cost from the API
response), **Ollama** (local, free) or **mock** (deterministic, used by tests;
`MOCK_LATENCY_MS=1500` makes it slow enough to watch the parallel branches).

Docker: `docker build -t helix . && docker run -p 8000:8000 -p 8501:8501 --env-file .env helix`

## API

| method | path            |                                              |
|--------|-----------------|----------------------------------------------|
| POST   | `/runs`         | start a template or custom graph (returns id) |
| GET    | `/runs/{id}`    | steps, outputs, sources, tokens, cost, timing |
| GET    | `/runs`         | recent runs                                   |
| GET    | `/metrics`      | per-agent success rate, latency, retries      |
| POST   | `/kb/documents` | index a document                              |
| GET    | `/kb/search`    | query the knowledge base                      |

Runs and steps are stored in SQLite (`data/helix.db`).

## Tests

```bash
pytest -q
```

28 tests, no network: graph validation, that parallel branches actually overlap,
that a step only sees its own dependencies, retries, skip propagation, the review
gate and its cap, chunking, search, persistence, and the API end to end. CI runs
them on every push.

## Layout

```
helix/
  workflow.py   graph validation + scheduler
  agents.py     the four agents
  llm.py        groq / ollama / mock
  rag.py        chunking, embeddings, FAISS
  store.py      SQLite run history and metrics
  templates.py  built-in workflows
  api.py        FastAPI
ui/dashboard.py Streamlit
```
