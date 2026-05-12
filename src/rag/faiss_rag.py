"""
Retrieval-Augmented Generation (RAG) System
Uses FAISS + Local Embeddings + Context Assembly
Free, scalable, and production-ready.
"""
import os
from typing import List, Dict, Optional, Callable
from pathlib import Path
from sentence_transformers import SentenceTransformer
import numpy as np
from src.memory.vector_memory import VectorMemory
from src.config import settings

class RAGSystem:
    """
    Production RAG Pipeline:
    1. Document ingestion & chunking
    2. Embedding generation (free local model)
    3. FAISS indexing
    4. Query embedding & retrieval
    5. Context assembly & re-ranking
    6. Augmented generation prompt
    """

    def __init__(self,
                 vector_memory: VectorMemory = None,
                 embedding_model: str = None,
                 chunk_size: int = 512,
                 chunk_overlap: int = 50,
                 top_k: int = 5):

        self.vector_memory = vector_memory or VectorMemory()
        self.embedding_model = embedding_model or settings.EMBEDDING_MODEL
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k

        # Re-ranking can be added here (free cross-encoder)
        self.use_reranker = False

    def chunk_text(self, text: str, source: str = "unknown") -> List[Dict]:
        """
        Smart text chunking with overlap.
        Preserves sentence boundaries when possible.
        """
        chunks = []
        sentences = text.replace("\n", " ").split(". ")
        current_chunk = ""
        chunk_id = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if len(current_chunk) + len(sentence) < self.chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append({
                        "text": current_chunk.strip(),
                        "metadata": {"source": source, "chunk_id": chunk_id},
                        "id": f"{source}_chunk_{chunk_id}"
                    })
                    chunk_id += 1

                # Overlap: keep last part of previous chunk
                overlap_text = ""
                if len(current_chunk) > self.chunk_overlap:
                    words = current_chunk.split()
                    overlap_words = words[-self.chunk_overlap//5:]  # approx words
                    overlap_text = " ".join(overlap_words) + " "

                current_chunk = overlap_text + sentence + ". "

        if current_chunk:
            chunks.append({
                "text": current_chunk.strip(),
                "metadata": {"source": source, "chunk_id": chunk_id},
                "id": f"{source}_chunk_{chunk_id}"
            })

        return chunks

    def ingest_document(self, text: str, source: str = "user_upload", metadata: Dict = None):
        """Ingest a document: chunk, embed, and index."""
        chunks = self.chunk_text(text, source)

        # Add extra metadata
        for chunk in chunks:
            if metadata:
                chunk["metadata"].update(metadata)

        self.vector_memory.add_documents(chunks)
        return len(chunks)

    def ingest_file(self, file_path: str, metadata: Dict = None):
        """Ingest a text file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        return self.ingest_document(text, source=path.name, metadata=metadata)

    def query(self, question: str, filter_source: str = None) -> Dict:
        """
        RAG Query Pipeline:
        1. Retrieve relevant chunks
        2. Assemble context
        3. Return structured result for agent consumption
        """
        # Retrieve
        results = self.vector_memory.search(question, top_k=self.top_k)

        if filter_source:
            results = [r for r in results if r["metadata"].get("source") == filter_source]

        if not results:
            return {
                "answer_context": "No relevant documents found in knowledge base.",
                "sources": [],
                "confidence": 0.0,
                "retrieved_chunks": 0
            }

        # Assemble context with source attribution
        context_parts = []
        sources = []

        for i, result in enumerate(results):
            source = result["metadata"].get("source", "unknown")
            context_parts.append(f"[Document {i+1}] Source: {source}\n{result['text']}")
            sources.append({
                "source": source,
                "score": result["score"],
                "doc_id": result["doc_id"]
            })

        context = "\n\n---\n\n".join(context_parts)

        # Calculate confidence based on retrieval scores
        avg_score = np.mean([r["score"] for r in results])
        confidence = min(avg_score * 1.2, 1.0)  # Scale to 0-1

        return {
            "answer_context": context,
            "sources": sources,
            "confidence": round(confidence, 2),
            "retrieved_chunks": len(results),
            "query": question
        }

    def generate_augmented_prompt(self, question: str, system_prompt: str = "") -> str:
        """Generate a full prompt with RAG context for LLM."""
        rag_result = self.query(question)

        prompt = f"""{system_prompt}

## Retrieved Context
{rag_result['answer_context']}

## Instructions
Based on the retrieved context above, answer the following question.
If the context doesn't contain enough information, say so clearly.
Always cite your sources using [Document X] format.

## Question
{question}

## Source Confidence: {rag_result['confidence']}
## Sources Retrieved: {rag_result['retrieved_chunks']}"""

        return prompt

    def get_stats(self) -> Dict:
        """Get RAG system statistics."""
        return {
            **self.vector_memory.get_stats(),
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "top_k_retrieval": self.top_k
        }
