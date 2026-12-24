"""Knowledge base: chunk -> embed -> FAISS inner-product index.

By default the vectors are hashed word counts: they match words, not meaning, but
need no model. For semantic search, install requirements-semantic.txt and set
EMBEDDINGS=sentence-transformers/all-MiniLM-L6-v2.

The index and chunk metadata are saved under data/index/ (FAISS file + JSON),
so ingested documents survive restarts.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

import faiss
import numpy as np

DIM_HASH = 4096  # enough slots that two different words rarely share one
# Words that say nothing about the topic. Without this, "the" and "of" match every note.
COMMON_WORDS = set(
    "a about an and are as at be by can do does for from how i in is it its my of on or should "
    "that the their this to was what when where which why will with you your "
    "background find relevant research".split()
)


@dataclass
class Chunk:
    id: str
    source: str
    text: str


@dataclass
class Hit:
    source: str
    text: str
    score: float


class HashEmbedder:
    dim = DIM_HASH
    min_score = 0.1  # one matching word in a long passage scores about 0.12

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, text in enumerate(texts):
            for tok in re.findall(r"[a-z0-9]+", text.lower()):
                if tok in COMMON_WORDS:
                    continue
                if len(tok) > 3 and tok.endswith("s"):
                    tok = tok[:-1]  # so that "chunks" matches "chunk"
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                out[i, h % self.dim] += 1.0
        return _normalize(out)


class STEmbedder:
    min_score = 0.2

    def __init__(self, name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(name)
        self.dim = self.model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        return _normalize(self.model.encode(texts, convert_to_numpy=True).astype("float32"))


def _normalize(x: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return x / norms


_embedder = None
_embedder_lock = threading.Lock()


def get_embedder():
    """One embedder per process. Loading MiniLM takes a few seconds, so it's shared."""
    global _embedder
    with _embedder_lock:
        if _embedder is None:
            name = os.getenv("EMBEDDINGS") or "hash"
            _embedder = HashEmbedder() if name == "hash" else STEmbedder(name)
    return _embedder


def chunk_text(text: str, source: str, max_chars: int = 600, overlap_sentences: int = 1) -> list[Chunk]:
    """Pack whole sentences into chunks of up to max_chars, repeating the last
    sentence of each chunk at the start of the next one."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", text) if s.strip()]
    chunks, current = [], []
    for sent in sentences:
        if current and sum(len(s) + 1 for s in current) + len(sent) > max_chars:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
        current.append(sent)
    if current:
        chunks.append(" ".join(current))
    return [Chunk(id=f"{source}#{i}", source=source, text=c) for i, c in enumerate(chunks)]


class KnowledgeBase:
    def __init__(self, index_dir: str | Path | None = "data/index"):
        """Without an index_dir, the index stays in memory."""
        self.dir = Path(index_dir) if index_dir else None
        self.embedder = get_embedder()
        self.chunks: list[Chunk] = []
        self.index = faiss.IndexFlatIP(self.embedder.dim)
        self._lock = threading.Lock()
        self._load()

    def __len__(self) -> int:
        return len(self.chunks)

    def sources(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self.chunks:
            counts[c.source] = counts.get(c.source, 0) + 1
        return counts

    def add(self, text: str, source: str) -> int:
        new = chunk_text(text, source)
        if not new:
            return 0
        vectors = self.embedder.encode([c.text for c in new])
        with self._lock:
            # Re-ingesting a source replaces it instead of duplicating it.
            if source in self.sources():
                self._drop_source(source)
            self.index.add(vectors)
            self.chunks.extend(new)
            self._save()
        return len(new)

    def search(self, query: str, k: int = 4, min_score: float | None = None) -> list[Hit]:
        if not self.chunks:
            return []
        if min_score is None:
            min_score = self.embedder.min_score
        q = self.embedder.encode([query])
        with self._lock:  # add() must not change the index or the chunks between these two steps
            scores, ids = self.index.search(q, min(k, len(self.chunks)))
            return [
                Hit(source=self.chunks[i].source, text=self.chunks[i].text, score=float(s))
                for s, i in zip(scores[0], ids[0])
                if i >= 0 and s >= min_score
            ]

    def _drop_source(self, source: str) -> None:
        # Reuse the stored vectors: embedding again is slow and would block searches.
        keep = [i for i, c in enumerate(self.chunks) if c.source != source]
        vectors = self.index.reconstruct_n(0, self.index.ntotal)[keep]
        self.index = faiss.IndexFlatIP(self.embedder.dim)
        self.index.add(vectors)
        self.chunks = [self.chunks[i] for i in keep]

    def _save(self) -> None:
        if self.dir is None:
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.dir / "chunks.faiss"))
        (self.dir / "chunks.json").write_text(json.dumps([asdict(c) for c in self.chunks]))

    def _load(self) -> None:
        if self.dir is None:
            return
        idx, meta = self.dir / "chunks.faiss", self.dir / "chunks.json"
        if not (idx.exists() and meta.exists()):
            return
        index = faiss.read_index(str(idx))
        if index.d != self.embedder.dim:
            return  # index was built with a different embedder; start fresh
        self.index = index
        self.chunks = [Chunk(**c) for c in json.loads(meta.read_text())]
