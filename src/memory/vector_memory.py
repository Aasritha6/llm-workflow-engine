"""
Vector Memory System using FAISS
Implements semantic memory retrieval with embeddings.
Free, local, and production-ready.
"""
import numpy as np
import faiss
import pickle
import json
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from sentence_transformers import SentenceTransformer
from src.config import settings

class VectorMemory:
    """
    Semantic memory using FAISS for fast similarity search.
    Features:
    - Local embedding model (free, no API calls)
    - Persistent FAISS index
    - Metadata storage
    - Add/update/delete operations
    """

    def __init__(self, 
                 index_path: str = None,
                 embedding_model: str = None,
                 dimension: int = 384):
        self.index_path = index_path or settings.FAISS_INDEX_PATH
        self.embedding_model_name = embedding_model or settings.EMBEDDING_MODEL
        self.dimension = dimension

        Path(self.index_path).parent.mkdir(parents=True, exist_ok=True)

        # Load embedding model (free, local)
        print(f"Loading embedding model: {self.embedding_model_name}")
        self.encoder = SentenceTransformer(self.embedding_model_name)

        self.index = None
        self.metadata = []
        self.id_map = {}
        self._load_or_create_index()

    def _load_or_create_index(self):
        """Load existing index or create new one."""
        index_file = f"{self.index_path}.faiss"
        meta_file = f"{self.index_path}.pkl"

        if Path(index_file).exists() and Path(meta_file).exists():
            self.index = faiss.read_index(index_file)
            with open(meta_file, "rb") as f:
                data = pickle.load(f)
                self.metadata = data["metadata"]
                self.id_map = data["id_map"]
            print(f"Loaded existing index with {len(self.metadata)} entries")
        else:
            # Create new FAISS index (IndexFlatIP = Inner Product = Cosine similarity for normalized vectors)
            self.index = faiss.IndexFlatIP(self.dimension)
            print("Created new FAISS index")

    def _get_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text."""
        embedding = self.encoder.encode(text, convert_to_numpy=True)
        # Normalize for cosine similarity
        embedding = embedding / np.linalg.norm(embedding)
        return embedding.astype(np.float32)

    def add(self, text: str, metadata: Dict = None, doc_id: str = None) -> int:
        """Add a document to vector memory."""
        embedding = self._get_embedding(text)
        embedding = embedding.reshape(1, -1)

        idx = len(self.metadata)
        self.index.add(embedding)

        self.metadata.append({
            "text": text,
            "metadata": metadata or {},
            "doc_id": doc_id or f"doc_{idx}",
            "index": idx
        })
        self.id_map[doc_id or f"doc_{idx}"] = idx

        self._save()
        return idx

    def add_documents(self, documents: List[Dict]):
        """Batch add documents. Each doc: {'text': str, 'metadata': dict, 'id': str}."""
        texts = [doc["text"] for doc in documents]
        embeddings = self.encoder.encode(texts, convert_to_numpy=True)

        # Normalize
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / norms
        embeddings = embeddings.astype(np.float32)

        start_idx = len(self.metadata)
        self.index.add(embeddings)

        for i, doc in enumerate(documents):
            idx = start_idx + i
            self.metadata.append({
                "text": doc["text"],
                "metadata": doc.get("metadata", {}),
                "doc_id": doc.get("id", f"doc_{idx}"),
                "index": idx
            })
            self.id_map[doc.get("id", f"doc_{idx}")] = idx

        self._save()
        print(f"Added {len(documents)} documents to vector memory")

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search for similar documents. Returns list with scores and metadata."""
        if len(self.metadata) == 0:
            return []

        embedding = self._get_embedding(query)
        embedding = embedding.reshape(1, -1)

        scores, indices = self.index.search(embedding, min(top_k, len(self.metadata)))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx < len(self.metadata):
                meta = self.metadata[idx]
                results.append({
                    "score": float(score),
                    "text": meta["text"][:500],  # Truncate for display
                    "metadata": meta["metadata"],
                    "doc_id": meta["doc_id"]
                })

        return results

    def delete(self, doc_id: str):
        """Delete document by ID (FAISS doesn't support true deletion, so we rebuild)."""
        if doc_id not in self.id_map:
            return False

        # Remove from metadata
        self.metadata = [m for m in self.metadata if m["doc_id"] != doc_id]
        self.id_map = {m["doc_id"]: i for i, m in enumerate(self.metadata)}

        # Rebuild index
        if len(self.metadata) > 0:
            texts = [m["text"] for m in self.metadata]
            embeddings = self.encoder.encode(texts, convert_to_numpy=True)
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            embeddings = embeddings / norms
            embeddings = embeddings.astype(np.float32)

            self.index = faiss.IndexFlatIP(self.dimension)
            self.index.add(embeddings)
        else:
            self.index = faiss.IndexFlatIP(self.dimension)

        self._save()
        return True

    def _save(self):
        """Persist index and metadata."""
        faiss.write_index(self.index, f"{self.index_path}.faiss")
        with open(f"{self.index_path}.pkl", "wb") as f:
            pickle.dump({
                "metadata": self.metadata,
                "id_map": self.id_map
            }, f)

    def get_stats(self) -> Dict:
        """Get vector memory statistics."""
        return {
            "total_documents": len(self.metadata),
            "dimension": self.dimension,
            "embedding_model": self.embedding_model_name,
            "index_path": self.index_path
        }
