import threading
import time

from fastapi.testclient import TestClient

from llm_workflow_engine.api import create_app
from llm_workflow_engine.llm import LLM
from llm_workflow_engine.rag import KnowledgeBase, chunk_text


def test_chunks_respect_size_and_overlap():
    text = " ".join(f"Sentence number {i} is here." for i in range(60))
    chunks = chunk_text(text, "doc", max_chars=200)
    assert len(chunks) > 3
    assert all(len(c.text) <= 230 for c in chunks)
    # last sentence of one chunk starts the next
    assert chunks[1].text.startswith(chunks[0].text.split(". ")[-1].rstrip("."))


def test_search_finds_the_right_document(kb):
    hits = kb.search("FAISS IndexFlatIP cosine similarity normalised")
    assert hits and hits[0].source in {"retrieval-augmented-generation", "vector-databases"}


def test_search_returns_nothing_for_unrelated_query(kb):
    assert kb.search("recipe for chocolate cake with frosting", min_score=0.3) == []


def test_hashed_search_ignores_common_words(kb):
    assert kb.search("Research: the history of the Roman empire") == []
    assert kb.search("sourdough bread") == []
    assert kb.search("Research: FAISS")
    assert kb.search("Research: chunk size for RAG")[0].source == "retrieval-augmented-generation"


def test_knowledge_base_can_stay_in_memory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    base = KnowledgeBase(None)
    base.add("Kittens sleep all day.", "cats")
    assert base.search("kittens")[0].source == "cats"
    assert list(tmp_path.iterdir()) == []


def test_reingesting_a_source_replaces_it(tmp_path):
    base = KnowledgeBase(tmp_path / "i")
    base.add("Alpha beta gamma. " * 50, "doc")
    first = len(base)
    base.add("Delta epsilon. " * 10, "doc")
    assert len(base) < first
    assert set(base.sources()) == {"doc"}


def test_index_persists(tmp_path):
    KnowledgeBase(tmp_path / "i").add("Persistent memory test sentence about kittens.", "cats")
    reopened = KnowledgeBase(tmp_path / "i")
    assert reopened.search("kittens")[0].source == "cats"


def test_search_is_safe_while_a_source_is_replaced(tmp_path):
    base = KnowledgeBase(tmp_path / "i")
    base.add(" ".join(f"Cats sentence number {i} is here." for i in range(100)), "doc")
    real_index = base.index
    writers = []

    class SlowIndex:
        """Finds the ids, then gives another thread time to shrink the document."""

        def search(self, q, k):
            base.index = real_index
            result = real_index.search(q, k)
            writers.append(threading.Thread(target=base.add, args=("Cats.", "doc")))
            writers[0].start()
            writers[0].join(timeout=0.5)
            return result

    base.index = SlowIndex()
    hits = base.search("cats sentence number 99", k=4)
    writers[0].join()
    assert len(hits) == 4
    assert all("Cats sentence" in h.text for h in hits)


def test_replacing_a_source_embeds_only_the_new_text(tmp_path):
    base = KnowledgeBase(tmp_path / "i")
    base.add("Old notes about dogs.", "doc")
    base.add("Kittens sleep all day.", "cats")
    real_embedder, embedded = base.embedder, []

    class CountingEmbedder:
        dim = real_embedder.dim
        min_score = real_embedder.min_score

        def encode(self, texts):
            embedded.extend(texts)
            return real_embedder.encode(texts)

    base.embedder = CountingEmbedder()
    base.add("New notes about birds.", "doc")
    assert embedded == ["New notes about birds."]
    assert base.search("kittens sleep")[0].source == "cats"
    assert base.search("notes about birds")[0].text == "New notes about birds."
    assert base.search("dogs") == []


# -- API -----------------------------------------------------------------------
def client(tmp_path):
    app = create_app(llm=LLM("mock"), data_dir=tmp_path, engine_kwargs={"backoff_s": 0})
    return TestClient(app)


def wait_for(c, run_id, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        run = c.get(f"/runs/{run_id}").json()
        if run["status"] != "running":
            return run
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_template_run_via_api(tmp_path):
    c = client(tmp_path)
    run_id = c.post("/runs", json={"template": "compare", "params": {"topic_a": "FAISS", "topic_b": "Weaviate"}}).json()["run_id"]
    run = wait_for(c, run_id)
    assert run["status"] == "done"
    assert {s["step_id"] for s in run["steps"]} == {"research_a", "research_b", "compare", "review"}
    assert run["totals"]["prompt_tokens"] > 0

    metrics = {m["agent"]: m for m in c.get("/metrics").json()}
    assert metrics["researcher"]["succeeded"] == 2


def test_custom_dag_via_api(tmp_path):
    c = client(tmp_path)
    steps = [
        {"id": "r", "agent": "researcher", "task": "RAG chunk size"},
        {"id": "w", "agent": "writer", "task": "summarise", "depends_on": ["r"]},
    ]
    run = wait_for(c, c.post("/runs", json={"steps": steps}).json()["run_id"])
    assert run["status"] == "done"
    assert run["workflow"] == "custom"


def test_needs_review_reaches_api_and_metrics(tmp_path, monkeypatch):
    monkeypatch.setenv("MOCK_VERDICT", "REVISE")
    c = client(tmp_path)
    run = wait_for(c, c.post("/runs", json={"template": "research_report", "params": {"topic": "FAISS"}}).json()["run_id"])
    assert run["status"] == "needs_review"
    assert {s["step_id"]: s["status"] for s in run["steps"]}["review"] == "needs_review"
    assert c.get("/runs").json()[0]["status"] == "needs_review"

    reviewer = {m["agent"]: m for m in c.get("/metrics").json()}["reviewer"]
    assert reviewer["succeeded"] == 1  # the call worked; it is the draft that has open problems
    assert reviewer["needs_review"] == 1


def test_invalid_dag_is_rejected(tmp_path):
    c = client(tmp_path)
    steps = [{"id": "a", "agent": "writer", "task": "x", "depends_on": ["b"]},
             {"id": "b", "agent": "writer", "task": "x", "depends_on": ["a"]}]
    resp = c.post("/runs", json={"steps": steps})
    assert resp.status_code == 422
    assert "cycle" in resp.json()["detail"]


def test_missing_template_params(tmp_path):
    resp = client(tmp_path).post("/runs", json={"template": "research_report"})
    assert resp.status_code == 422


def test_search_rejects_a_result_count_below_one(tmp_path):
    c = TestClient(client(tmp_path).app, raise_server_exceptions=False)
    assert c.get("/kb/search", params={"q": "FAISS", "k": 0}).status_code == 422


def test_knowledge_base_endpoints(tmp_path):
    c = client(tmp_path)
    assert c.post("/kb/documents", json={"source": "notes", "text": "The engine retries failed steps with exponential backoff."}).json()["chunks"] == 1
    assert c.get("/kb/search", params={"q": "exponential backoff retries"}).json()[0]["source"] in {"notes", "multi-agent-systems"}
    assert "notes" in c.get("/kb/sources").json()
    assert c.get("/health").json()["provider"] == "mock"
