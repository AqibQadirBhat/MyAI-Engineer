from __future__ import annotations

from pathlib import Path

from app.rag.ingestion import ingest_document
from app.rag.store import KnowledgeStore
from app.rag.retriever import KnowledgeRetriever


class RAGPipeline:
    """Unified document ingestion, storage and retrieval."""

    def __init__(self, db_path: str | Path):
        self.store = KnowledgeStore(db_path)
        self.retriever = KnowledgeRetriever(self.store)

    def add_document(
        self,
        file_path: str | Path,
        chunk_size: int = 500,
        overlap: int = 50,
    ) -> dict:
        document = ingest_document(
            file_path,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        count = self.store.add_chunks(
            document["filename"],
            document["chunks"],
        )

        return {
            "filename": document["filename"],
            "chunk_count": count,
            "status": "indexed",
        }

    def search(self, query: str, limit: int = 5) -> list[dict]:
        return self.retriever.search(query, limit)

    def list_documents(self) -> list[str]:
        return self.store.list_sources()
