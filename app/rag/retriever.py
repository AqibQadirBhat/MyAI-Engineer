from __future__ import annotations

from app.rag.store import KnowledgeStore


class KnowledgeRetriever:
    """Search stored document chunks using keyword matching."""

    def __init__(self, store: KnowledgeStore):
        self.store = store

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if not query.strip():
            raise ValueError("Search query cannot be empty")

        if limit <= 0:
            raise ValueError("Limit must be positive")

        terms = query.lower().split()

        if not terms:
            raise ValueError("Search query cannot be empty")

        conditions = " OR ".join(
            ["LOWER(content) LIKE ?" for _ in terms]
        )

        parameters = [f"%{term}%" for term in terms]

        with self.store.connect() as connection:
            rows = connection.execute(
                f"""
                SELECT id, source, chunk_index, content, created_at
                FROM knowledge_chunks
                WHERE {conditions}
                """,
                parameters,
            ).fetchall()

        results = [dict(row) for row in rows]

        for result in results:
            content = result["content"].lower()
            result["score"] = sum(
                content.count(term) for term in terms
            )

        results.sort(
            key=lambda item: (
                -item["score"],
                item["source"],
                item["chunk_index"],
            )
        )

        return results[:limit]
