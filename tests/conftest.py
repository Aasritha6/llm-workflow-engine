import os
from pathlib import Path

# Offline, deterministic embeddings and no app built at import time.
os.environ["EMBEDDINGS"] = "hash"
os.environ["WORKFLOW_NO_APP"] = "1"
os.environ.pop("GROQ_API_KEY", None)
os.environ["LLM_PROVIDER"] = "mock"
# Set here so that a developer's own .env can't change or slow down the tests.
os.environ["MOCK_VERDICT"] = "PASS"
os.environ["MOCK_LATENCY_MS"] = "0"

import pytest  # noqa: E402

from llm_workflow_engine.rag import KnowledgeBase  # noqa: E402

KNOWLEDGE = Path(__file__).resolve().parent.parent / "data" / "knowledge"


@pytest.fixture
def kb(tmp_path):
    base = KnowledgeBase(tmp_path / "index")
    for path in sorted(KNOWLEDGE.glob("*.md")):
        base.add(path.read_text(), source=path.stem)
    return base
