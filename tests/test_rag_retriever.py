import pytest

from app.rag.store import KnowledgeStore
from app.rag.retriever import KnowledgeRetriever


@pytest.fixture
def retriever(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.db")

    store.add_chunks(
        "ai.txt",
        [
            "Python is a programming language.",
            "Python helps build AI agents.",
            "AI agents can use tools and memory.",
            "Database systems store information.",
        ],
    )

    return KnowledgeRetriever(store)


def test_search_finds_matching_chunks(retriever):
    results = retriever.search("Python")

    assert len(results) == 2
    assert all("Python" in item["content"] for item in results)


def test_search_is_case_insensitive(retriever):
    results = retriever.search("python")

    assert len(results) == 2


def test_search_ranks_relevant_results(retriever):
    results = retriever.search("Python AI")

    assert results[0]["content"] == "Python helps build AI agents."
    assert results[0]["score"] == 2


def test_search_respects_limit(retriever):
    results = retriever.search("AI Python", limit=1)

    assert len(results) == 1


def test_empty_query_is_rejected(retriever):
    with pytest.raises(ValueError, match="empty"):
        retriever.search(" ")


def test_invalid_limit_is_rejected(retriever):
    with pytest.raises(ValueError, match="positive"):
        retriever.search("Python", limit=0)


def test_search_without_matches_returns_empty_list(retriever):
    assert retriever.search("quantum") == []
