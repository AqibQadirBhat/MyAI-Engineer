from __future__ import annotations

from pathlib import Path

from app.rag.chunker import chunk_text


SUPPORTED_EXTENSIONS = {".txt", ".md"}


def ingest_document(
    file_path: str | Path,
    chunk_size: int = 500,
    overlap: int = 50,
) -> dict:
    """Read a supported document and split it into chunks."""

    path = Path(file_path)

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    if not path.is_file():
        raise FileNotFoundError(f"Document not found: {path.name}")

    content = path.read_text(encoding="utf-8").strip()

    if not content:
        raise ValueError("Document is empty")

    chunks = chunk_text(
        content,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return {
        "filename": path.name,
        "content": content,
        "chunks": chunks,
        "chunk_count": len(chunks),
    }
