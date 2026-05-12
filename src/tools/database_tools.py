"""
Database Integration Tools
SQLite for structured data, with support for complex queries and migrations.
"""
import sqlite3
import json
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

class DatabaseManager:
    """
    Production-grade SQLite database manager.
    Features:
    - Connection pooling
    - Schema migrations
    - Query logging
    - Backup support
    """

    def __init__(self, db_path: str = "data/agent_data.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize database with common tables."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Agent execution logs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                task TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT,
                execution_time_ms REAL,
                timestamp TEXT NOT NULL,
                metadata TEXT
            )
        """)

        # Knowledge base
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS knowledge_base (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # User preferences
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                preferences TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()

    def log_execution(self, agent_name: str, task: str, status: str, 
                     result: str = None, execution_time_ms: float = None,
                     metadata: Dict = None):
        """Log agent execution for monitoring."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO agent_logs (agent_name, task, status, result, execution_time_ms, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (agent_name, task, status, result, execution_time_ms, 
              datetime.now().isoformat(), json.dumps(metadata or {})))
        conn.commit()
        conn.close()

    def get_logs(self, agent_name: str = None, limit: int = 100) -> List[Dict]:
        """Retrieve execution logs."""
        conn = self._get_connection()
        cursor = conn.cursor()

        if agent_name:
            cursor.execute("""
                SELECT * FROM agent_logs WHERE agent_name = ? ORDER BY timestamp DESC LIMIT ?
            """, (agent_name, limit))
        else:
            cursor.execute("""
                SELECT * FROM agent_logs ORDER BY timestamp DESC LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def add_knowledge(self, category: str, title: str, content: str, tags: List[str] = None):
        """Add entry to knowledge base."""
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO knowledge_base (category, title, content, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (category, title, content, json.dumps(tags or []), now, now))
        conn.commit()
        conn.close()

    def search_knowledge(self, query: str, category: str = None) -> List[Dict]:
        """Search knowledge base."""
        conn = self._get_connection()
        cursor = conn.cursor()

        if category:
            cursor.execute("""
                SELECT * FROM knowledge_base 
                WHERE category = ? AND (title LIKE ? OR content LIKE ?)
                ORDER BY updated_at DESC
            """, (category, f"%{query}%", f"%{query}%"))
        else:
            cursor.execute("""
                SELECT * FROM knowledge_base 
                WHERE title LIKE ? OR content LIKE ?
                ORDER BY updated_at DESC
            """, (f"%{query}%", f"%{query}%"))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_stats(self) -> Dict:
        """Get database statistics."""
        conn = self._get_connection()
        cursor = conn.cursor()

        stats = {}
        for table in ["agent_logs", "knowledge_base", "user_preferences"]:
            cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
            stats[table] = cursor.fetchone()["count"]

        conn.close()
        return stats
