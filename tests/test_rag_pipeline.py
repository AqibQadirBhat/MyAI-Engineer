import pytest

from app.rag.pipeline import RAGPipeline


@pytest.fixture
def pipeline(tmp_path):
    return RAGPipeline(tmp_path / "knowledge.db")


def test_add_document(pipeline, tmp_path):
    document = tmp_path / "ai.txt"
    document.write_text("AI agents use tools and memory.", encoding="utf-8")

    result = pipeline.add_document(document)

    assert result["filename"] == "ai.txt"
    assert result["chunk_count"] == 1
    assert result["status"] == "indexed"


def test_search_indexed_document(pipeline, tmp_path):
    document = tmp_path / "ai.txt"
    document.write_text("AI agents use tools and memory.", encoding="utf-8")

    pipeline.add_document(document)

    results = pipeline.search("agents")

    assert len(results) == 1
    assert "agents" in results[0]["content"]


def test_list_indexed_documents(pipeline, tmp_path):
    document = tmp_path / "notes.md"
    document.write_text("# MyAIEngineer\nKnowledge system", encoding="utf-8")

    pipeline.add_document(document)

    assert pipeline.list_documents() == ["notes.md"]


def test_document_replacement(pipeline, tmp_path):
    document = tmp_path / "notes.txt"

    document.write_text("Old information", encoding="utf-8")
    pipeline.add_document(document)

    document.write_text("New information", encoding="utf-8")
    pipeline.add_document(document)

    assert pipeline.search("Old") == []
    assert len(pipeline.search("New")) == 1


def test_missing_document_is_rejected(pipeline):
    with pytest.raises(FileNotFoundError):
        pipeline.add_document("missing.txt")


def test_search_empty_query_is_rejected(pipeline):
    with pytest.raises(ValueError):
        pipeline.search(" ")
