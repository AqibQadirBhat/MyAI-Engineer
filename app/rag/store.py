from __future__ import annotations

import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "knowledge.db"


class KnowledgeStore:
    """Persistent storage for document chunks."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source, chunk_index)
                )
                """
            )

    def add_chunks(self, source: str, chunks: list[str]) -> int:
        if not source.strip():
            raise ValueError("Source cannot be empty")

        if not chunks:
            raise ValueError("Chunks cannot be empty")

        if any(not chunk.strip() for chunk in chunks):
            raise ValueError("Chunks cannot contain empty text")

        with self.connect() as connection:
            connection.execute(
                "DELETE FROM knowledge_chunks WHERE source = ?",
                (source,),
            )

            connection.executemany(
                """
                INSERT INTO knowledge_chunks
                (source, chunk_index, content)
                VALUES (?, ?, ?)
                """,
                [
                    (source, index, chunk)
                    for index, chunk in enumerate(chunks)
                ],
            )

        return len(chunks)

    def get_chunks(self, source: str) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, source, chunk_index, content, created_at
                FROM knowledge_chunks
                WHERE source = ?
                ORDER BY chunk_index ASC
                """,
                (source,),
            ).fetchall()

            return [dict(row) for row in rows]

    def list_sources(self) -> list[str]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT DISTINCT source
                FROM knowledge_chunks
                ORDER BY source ASC
                """
            ).fetchall()

            return [row["source"] for row in rows]
