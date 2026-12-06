import pytest

from app.rag.store import KnowledgeStore


def test_add_and_retrieve_chunks(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    count = store.add_chunks(
        "notes.txt",
        ["First section", "Second section"],
    )

    chunks = store.get_chunks("notes.txt")

    assert count == 2
    assert len(chunks) == 2
    assert chunks[0]["content"] == "First section"
    assert chunks[1]["content"] == "Second section"


def test_storage_persists_between_instances(tmp_path):
    db_path = tmp_path / "knowledge.db"

    first = KnowledgeStore(db_path)
    first.add_chunks("notes.txt", ["Persistent knowledge"])

    second = KnowledgeStore(db_path)

    chunks = second.get_chunks("notes.txt")

    assert len(chunks) == 1
    assert chunks[0]["content"] == "Persistent knowledge"


def test_list_sources(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    store.add_chunks("a.txt", ["Document A"])
    store.add_chunks("b.md", ["Document B"])

    assert store.list_sources() == ["a.txt", "b.md"]


def test_replacing_document_chunks(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    store.add_chunks("notes.txt", ["Old section"])
    store.add_chunks(
        "notes.txt",
        ["New section one", "New section two"],
    )

    chunks = store.get_chunks("notes.txt")

    assert len(chunks) == 2
    assert chunks[0]["content"] == "New section one"
    assert chunks[1]["content"] == "New section two"


def test_different_sources_are_isolated(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    store.add_chunks("a.txt", ["Knowledge A"])
    store.add_chunks("b.txt", ["Knowledge B"])

    assert store.get_chunks("a.txt")[0]["content"] == "Knowledge A"
    assert store.get_chunks("b.txt")[0]["content"] == "Knowledge B"


def test_empty_source_rejected(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    with pytest.raises(ValueError, match="Source"):
        store.add_chunks(" ", ["Knowledge"])


def test_empty_chunks_rejected(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    with pytest.raises(ValueError, match="Chunks"):
        store.add_chunks("notes.txt", [])


def test_blank_chunk_rejected(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    with pytest.raises(ValueError, match="empty"):
        store.add_chunks("notes.txt", ["Valid", " "])


def test_unknown_source_returns_empty_list(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    assert store.get_chunks("missing.txt") == []
