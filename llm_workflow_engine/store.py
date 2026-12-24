"""SQLite history of runs and steps, used by the API and the dashboard."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from llm_workflow_engine.workflow import Run, StepRun

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    workflow TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at REAL NOT NULL,
    finished_at REAL,
    totals TEXT
);
CREATE TABLE IF NOT EXISTS steps (
    run_id TEXT NOT NULL REFERENCES runs(id),
    step_id TEXT NOT NULL,
    agent TEXT NOT NULL,
    task TEXT NOT NULL,
    depends_on TEXT NOT NULL,
    status TEXT NOT NULL,
    output TEXT,
    error TEXT,
    attempts INTEGER,
    revisions INTEGER,
    started_at REAL,
    finished_at REAL,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    cost_usd REAL,
    llm_ms REAL,
    sources TEXT,
    PRIMARY KEY (run_id, step_id)
);
"""


class Store:
    def __init__(self, path: str | Path = "data/workflow.db"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()  # steps finish on worker threads
        with self._lock:
            self._conn.executescript(SCHEMA)

    def save_run(self, run: Run) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?)",
                (run.id, run.workflow, run.status, run.started_at, run.finished_at, json.dumps(run.totals())),
            )
            for sr in run.steps.values():
                self._write_step(run.id, sr)

    def save_step(self, run: Run, sr: StepRun) -> None:
        with self._lock, self._conn:
            self._write_step(run.id, sr)

    def _write_step(self, run_id: str, sr: StepRun) -> None:
        s = sr.step
        self._conn.execute(
            "INSERT OR REPLACE INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                run_id, s.id, s.agent, s.task, json.dumps(s.depends_on), sr.status, sr.output, sr.error,
                sr.attempts, sr.revisions, sr.started_at, sr.finished_at, sr.prompt_tokens,
                sr.completion_tokens, sr.cost_usd, sr.llm_ms, json.dumps(sr.sources),
            ),
        )

    def get_run(self, run_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            steps = self._conn.execute(
                "SELECT * FROM steps WHERE run_id = ? ORDER BY started_at IS NULL, started_at", (run_id,)
            ).fetchall()
        run = dict(row)
        run["totals"] = json.loads(run["totals"] or "{}")
        run["steps"] = [self._step_dict(s) for s in steps]
        return run

    def list_runs(self, limit: int = 50) -> list[dict]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)).fetchall()
        return [{**dict(r), "totals": json.loads(r["totals"] or "{}")} for r in rows]

    def agent_metrics(self) -> list[dict]:
        """Per-agent averages across all finished steps."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT agent,
                       COUNT(*) AS steps,
                       SUM(status IN ('done', 'needs_review')) AS succeeded,
                       SUM(status = 'needs_review') AS needs_review,
                       SUM(status = 'failed') AS failed,
                       AVG((finished_at - started_at) * 1000) AS avg_ms,
                       SUM(prompt_tokens + completion_tokens) AS tokens,
                       SUM(cost_usd) AS cost_usd,
                       SUM(attempts - 1) AS retries,
                       SUM(revisions) AS revisions
                FROM steps
                WHERE finished_at IS NOT NULL
                GROUP BY agent ORDER BY agent
                """
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _step_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["depends_on"] = json.loads(d["depends_on"])
        d["sources"] = json.loads(d["sources"] or "[]")
        if d["started_at"] and d["finished_at"]:
            d["duration_ms"] = round((d["finished_at"] - d["started_at"]) * 1000, 1)
        return d
