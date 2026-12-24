# LLM Workflow Engine

A small Python engine that runs LLM steps as a dependency graph, with parallel branches, retries and a review step that can send work back.

**[Live demo](https://llm-workflow-engine.onrender.com)** · [Portfolio](https://portfolio-coral-two-53.vercel.app)

[![tests](https://github.com/Aasritha6/llm-workflow-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/Aasritha6/llm-workflow-engine/actions/workflows/ci.yml)

![A research report run: three steps, one revision, and a warning that the last review did not pass](docs/dashboard.png)

*The live demo with a real model (`openai/gpt-oss-120b` on Groq). The reviewer sent the draft back once and still did not
pass it, so the run ends as `needs_review` instead of `done`.*

## Try it in a minute

The demo runs on a free server, so the first load can take a minute.

1. Choose `research_report`, type "chunk size for RAG" and press Start.
2. Open the draft and the review to see what each step wrote.
3. Choose `compare` to see two research steps run at the same time.

## What it does

You describe a job as steps that depend on each other, for example research, then code
and docs, then review. The engine runs independent steps at the same time and gives each step
only the output of the steps it depends on. It records tokens, cost and time per step in
SQLite and shows them in a Streamlit dashboard.

There are four kinds of step. Each is a system prompt; all of them use the same model.

| agent      | does                                                                    |
|------------|-------------------------------------------------------------------------|
| researcher | searches the knowledge base and answers from the passages it finds (RAG) |
| writer     | turns earlier output into markdown                                      |
| coder      | writes a small Python solution with tests (the code is not executed)    |
| reviewer   | lists problems and ends with `VERDICT: PASS` or `VERDICT: REVISE`       |

## Use your own key

Nobody needs a key to try the live demo. After the free runs,
the mock model is used and the page says so. To carry on with the real model, open "Use your own
key" in the sidebar and add your own Groq key. The demo's limits then don't apply, and its own key is
never used for you, even if yours fails.

Your key is kept only in your browser session's memory on the server. It is passed along as a function
argument (`ui/own_key.py`), and never put in a global variable, an environment variable, a shared
cache, a log or a file. A test lets two visitors use the app at the same time and checks which key every
request carried.

## Run it

In a Python 3.12 virtual environment:

```bash
pip install -r requirements.txt
cp .env.example .env
python -m llm_workflow_engine compare topic_a=FAISS topic_b=Weaviate
```

This works without an API key: it uses the mock model, so the output is placeholder text.
For real output, edit `.env`: add a `GROQ_API_KEY`, or set `LLM_PROVIDER=ollama` to use a
local Ollama server.

The dashboard and the API run separately:

```bash
streamlit run ui/dashboard.py
uvicorn llm_workflow_engine.api:app --port 8000
```

The dashboard runs the engine itself. Every visitor gets their own runs and documents, which are
kept in memory and lost when the page is reloaded. The API saves its runs in `data/`.

Two settings help when trying the mock model: `MOCK_LATENCY_MS=1500` slows it down enough
to watch the parallel steps, and `MOCK_VERDICT=REVISE` shows the revision path.

## Results

| what                                                      | result |
|-----------------------------------------------------------|--------|
| `compare`: time from start to finish, two branches in parallel | 4.8 s (4.7 to 4.9) |
| `compare`: the same four LLM calls added up               | 6.0 s  |
| review gate on or off, with a real model                  | not measured yet |

The first time is the median and range of 10 runs on one machine (WSL2), with the mock
model fixed at 1.5 s per call. Both times measure the scheduler, not a real model.

`python scripts/compare_review_gate.py` measures the review gate. It scores each report
before and after review and writes the scores, tokens, cost and time to `results/`. So far
it has only been run with the mock model, to check that it works. Mock scores say nothing
about quality, so none are shown here.

## How it works

**Scheduler (`llm_workflow_engine/workflow.py`)**

1. **Validate.** Unknown agents, missing dependencies, duplicate ids and cycles are
   rejected before anything runs. The cycle check is Kahn's algorithm.
2. **Schedule.** Every step whose dependencies are done goes into a thread pool. LLM calls
   spend their time waiting on the network, so threads are enough.
3. **Retry.** A failing step is tried again after 1 s and 2 s. If it still fails, the steps
   that depend on it are marked `skipped` and unrelated branches keep going.
4. **Review gate.** A reviewer step can name the step it `reviews`. On `REVISE`, that step
   runs again with its previous draft and the review, and is then reviewed again. Other
   steps that use the draft wait until the review ends. There is one revision at most. If
   the last verdict is not a clear `PASS`, the run ends as `needs_review`, not `done`.

Built-in workflows (`llm_workflow_engine/templates.py`):

```
research_report   research -> draft -> review
build_feature     research -> {code, docs} -> review
compare           {research_a, research_b} -> compare -> review
```

You can also post your own graph to `/runs`:

```json
{"steps": [
  {"id": "r", "agent": "researcher", "task": "How do I pick a RAG chunk size?"},
  {"id": "w", "agent": "writer", "task": "One-page guide", "depends_on": ["r"]},
  {"id": "v", "agent": "reviewer", "task": "Check it", "depends_on": ["r", "w"], "reviews": "w"}
]}
```

**Knowledge base (`llm_workflow_engine/rag.py`)**

Text is split into chunks of about 600 characters with one sentence of overlap, turned into
vectors and stored in a FAISS `IndexFlatIP`. The vectors are normalised, so the inner product is
the cosine similarity. By default they are hashed word counts, so search matches words, not
meaning. For semantic search with `all-MiniLM-L6-v2`, install `requirements-semantic.txt` (it
pulls in PyTorch, several GB on Linux) and set `EMBEDDINGS` as shown in `.env.example`. Matches
below a cutoff (0.1 for word counts, 0.2 for MiniLM) are dropped, and the researcher is told when
nothing was found. Adding a source again replaces the old version. Four short notes in `data/knowledge/` are indexed on first
start.

**API (`llm_workflow_engine/api.py`)**

| method | path            |                                               |
|--------|-----------------|-----------------------------------------------|
| POST   | `/runs`         | start a template or custom graph (returns id) |
| GET    | `/runs/{id}`    | steps, outputs, sources, tokens, cost, timing |
| GET    | `/runs`         | recent runs                                   |
| GET    | `/metrics`      | per-agent success rate, latency, tokens       |
| POST   | `/kb/documents` | index a document                              |
| GET    | `/kb/search`    | query the knowledge base                      |

**Tests**

`pytest -q` runs 103 tests with the mock model and no API key. GitHub Actions runs them on
every push.

## Known limits

- The order of steps is fixed by the graph. No agent plans the work or picks the next step;
  the only decision a model makes is the reviewer's verdict.
- The reviewer can miss things. In a real run it passed a report with an overlap of "10-20 tokens"
  that was not in the notes.
- A review with a missing or unusual verdict, or one cut off at the token limit, ends as
  `needs_review` without a revision. A draft that was cut off is not marked.
- If a review fails after its retries, or the revision does, the run ends as `partial` and
  steps waiting for that review still run, using the latest draft.
- A step can have only one reviewer, and a step can't sit between a draft and its review.
  Both are rejected when the run is submitted.
- Runs live in the API process. If it stops in the middle of a run, that run stays
  `running` in the history and is not resumed.
- The dashboard limits model calls per visitor and per day (`llm_workflow_engine/limits.py`). A
  visitor is recognised by a hash of their IP address, so people on one network share a limit.
- The API has no login or rate limit, so run it locally only.
- Cost uses a small price table in `llm_workflow_engine/llm.py`. Groq models that aren't in it count as $0.
