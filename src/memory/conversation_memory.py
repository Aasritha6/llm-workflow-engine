"""
Advanced Memory Systems for AI Agents
Implements short-term, long-term, and episodic memory with SQLite backend.
Supports conversation history, entity extraction, and memory summarization.
"""
import sqlite3
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import threading

@dataclass
class MemoryEntry:
    """Single memory entry with metadata."""
    id: Optional[int] = None
    session_id: str = ""
    agent_name: str = ""
    role: str = ""  # 'user', 'assistant', 'system', 'tool'
    content: str = ""
    timestamp: str = ""
    metadata: Dict[str, Any] = None
    importance_score: float = 0.5  # 0.0 to 1.0

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

class ConversationMemory:
    """
    Persistent conversation memory with SQLite.
    Features:
    - Session-based conversation tracking
    - Importance scoring for memory retention
    - Semantic search preparation
    - Memory summarization for long contexts
    """

    def __init__(self, db_path: str = "data/agent_memory.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_db()

    def _get_connection(self):
        """Thread-safe connection handling."""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self._local.connection.row_factory = sqlite3.Row
        return self._local.connection

    def _init_db(self):
        """Initialize memory tables."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                metadata TEXT,
                importance_score REAL DEFAULT 0.5
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memory_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                summary TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                message_count INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_session ON conversations(session_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp)
        """)

        conn.commit()

    def add_memory(self, entry: MemoryEntry) -> int:
        """Add a new memory entry. Returns entry ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO conversations 
            (session_id, agent_name, role, content, timestamp, metadata, importance_score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            entry.session_id, entry.agent_name, entry.role,
            entry.content, entry.timestamp,
            json.dumps(entry.metadata), entry.importance_score
        ))

        conn.commit()
        return cursor.lastrowid

    def get_conversation_history(
        self, 
        session_id: str, 
        limit: int = 50,
        min_importance: float = 0.0
    ) -> List[MemoryEntry]:
        """Retrieve conversation history for a session."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM conversations 
            WHERE session_id = ? AND importance_score >= ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (session_id, min_importance, limit))

        rows = cursor.fetchall()
        entries = []
        for row in rows:
            entries.append(MemoryEntry(
                id=row["id"],
                session_id=row["session_id"],
                agent_name=row["agent_name"],
                role=row["role"],
                content=row["content"],
                timestamp=row["timestamp"],
                metadata=json.loads(row["metadata"]) if row["metadata"] else {},
                importance_score=row["importance_score"]
            ))
        return list(reversed(entries))

    def get_recent_context(self, session_id: str, n_messages: int = 10) -> List[Dict]:
        """Get recent messages formatted for LLM context."""
        entries = self.get_conversation_history(session_id, limit=n_messages)
        return [
            {"role": e.role, "content": e.content, "agent": e.agent_name}
            for e in entries
        ]

    def summarize_session(self, session_id: str) -> str:
        """Create a summary of the entire session for long-term memory."""
        entries = self.get_conversation_history(session_id, limit=1000)

        if not entries:
            return "No conversation history found."

        # Simple extractive summarization
        key_points = []
        user_goals = []
        outcomes = []

        for entry in entries:
            if entry.role == "user":
                # Extract goals/intents
                content = entry.content.lower()
                if any(word in content for word in ["want", "need", "help", "create", "build"]):
                    user_goals.append(entry.content[:200])
            elif entry.role == "assistant":
                # Extract outcomes
                if len(entry.content) > 100:
                    outcomes.append(entry.content[:200])

        summary = f"""Session Summary ({session_id}):
Total Messages: {len(entries)}
User Goals: {len(user_goals)}
Key Goals:
"""
        for i, goal in enumerate(user_goals[:5], 1):
            summary += f"{i}. {goal}\n"

        summary += f"\nKey Outcomes:\n"
        for i, out in enumerate(outcomes[:3], 1):
            summary += f"{i}. {out}\n"

        # Store summary
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO memory_summaries (session_id, summary, timestamp, message_count)
            VALUES (?, ?, ?, ?)
        """, (session_id, summary, datetime.now().isoformat(), len(entries)))
        conn.commit()

        return summary

    def search_memories(
        self, 
        query: str, 
        session_id: Optional[str] = None,
        limit: int = 10
    ) -> List[MemoryEntry]:
        """Simple keyword-based memory search (enhanced by vector search in vector_memory.py)."""
        conn = self._get_connection()
        cursor = conn.cursor()

        query_terms = query.lower().split()

        if session_id:
            cursor.execute("""
                SELECT * FROM conversations 
                WHERE session_id = ?
                ORDER BY timestamp DESC
            """, (session_id,))
        else:
            cursor.execute("SELECT * FROM conversations ORDER BY timestamp DESC")

        rows = cursor.fetchall()
        results = []

        for row in rows:
            content = row["content"].lower()
            score = sum(1 for term in query_terms if term in content) / len(query_terms)
            if score > 0:
                entry = MemoryEntry(
                    id=row["id"],
                    session_id=row["session_id"],
                    agent_name=row["agent_name"],
                    role=row["role"],
                    content=row["content"],
                    timestamp=row["timestamp"],
                    metadata=json.loads(row["metadata"]) if row["metadata"] else {},
                    importance_score=row["importance_score"]
                )
                results.append((score, entry))

        results.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in results[:limit]]

    def update_importance(self, memory_id: int, score: float):
        """Update importance score based on agent feedback."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE conversations SET importance_score = ? WHERE id = ?
        """, (score, memory_id))
        conn.commit()

    def clear_session(self, session_id: str):
        """Clear all memories for a session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        conn.commit()

    def get_stats(self) -> Dict:
        """Get memory system statistics."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as total FROM conversations")
        total = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(DISTINCT session_id) as sessions FROM conversations")
        sessions = cursor.fetchone()["sessions"]

        cursor.execute("SELECT AVG(importance_score) as avg_importance FROM conversations")
        avg_imp = cursor.fetchone()["avg_importance"] or 0

        return {
            "total_memories": total,
            "active_sessions": sessions,
            "average_importance": round(avg_imp, 2),
            "db_path": self.db_path
        }
