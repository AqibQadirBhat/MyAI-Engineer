from __future__ import annotations

import json
import sqlite3

from pathlib import Path
from typing import Any


class TraceStore:
    """Persist and retrieve agent execution traces using SQLite."""

    def __init__(self, db_path: str | Path = "data/agent_traces.db"):
        self.db_path = str(db_path)

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=10)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS execution_traces (
                    trace_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    duration_ms REAL,
                    event_count INTEGER NOT NULL,
                    trace_json TEXT NOT NULL,
                    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def save(self, trace: dict[str, Any]) -> None:
        trace_id = trace.get("trace_id")

        if not isinstance(trace_id, str) or not trace_id.strip():
            raise ValueError("Trace must contain a valid trace_id.")

        events = trace.get("events")

        if not isinstance(events, list):
            raise ValueError("Trace events must be a list.")

        serialized = json.dumps(trace, ensure_ascii=False)

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO execution_traces (
                    trace_id,
                    status,
                    started_at,
                    completed_at,
                    duration_ms,
                    event_count,
                    trace_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trace_id) DO UPDATE SET
                    status = excluded.status,
                    completed_at = excluded.completed_at,
                    duration_ms = excluded.duration_ms,
                    event_count = excluded.event_count,
                    trace_json = excluded.trace_json
                """,
                (
                    trace_id,
                    trace.get("status", "unknown"),
                    trace.get("started_at"),
                    trace.get("completed_at"),
                    trace.get("duration_ms"),
                    len(events),
                    serialized,
                ),
            )

    def get(self, trace_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT trace_json
                FROM execution_traces
                WHERE trace_id = ?
                """,
                (trace_id,),
            ).fetchone()

        return json.loads(row[0]) if row else None

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000.")

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT trace_json
                FROM execution_traces
                ORDER BY saved_at DESC, rowid DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [json.loads(row[0]) for row in rows]
