import pytest

from app.rag.ingestion import ingest_document


def test_ingest_text_document(tmp_path):
    document = tmp_path / "notes.txt"
    document.write_text("one two three four five", encoding="utf-8")

    result = ingest_document(
        document,
        chunk_size=3,
        overlap=1,
    )

    assert result["filename"] == "notes.txt"
    assert result["content"] == "one two three four five"
    assert result["chunk_count"] == 2
    assert result["chunks"] == [
        "one two three",
        "three four five",
    ]


def test_ingest_markdown_document(tmp_path):
    document = tmp_path / "notes.md"
    document.write_text("# MyAIEngineer\nKnowledge system", encoding="utf-8")

    result = ingest_document(document)

    assert result["filename"] == "notes.md"
    assert "# MyAIEngineer" in result["content"]
    assert result["chunk_count"] == 1


def test_unsupported_document_format(tmp_path):
    document = tmp_path / "notes.pdf"
    document.write_text("Sample", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported"):
        ingest_document(document)


def test_missing_document():
    with pytest.raises(FileNotFoundError):
        ingest_document("missing.txt")


def test_empty_document(tmp_path):
    document = tmp_path / "empty.txt"
    document.write_text("   ", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        ingest_document(document)
