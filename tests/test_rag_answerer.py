import pytest

from app.rag.answerer import GroundedAnswerer


class FakeRetriever:
    def __init__(self, passages):
        self.passages = passages
        self.last_query = None
        self.last_limit = None

    def search(self, query, limit=5):
        self.last_query = query
        self.last_limit = limit
        return self.passages


class FakeProvider:
    def __init__(self):
        self.last_prompt = None
        self.called = False

    def generate(self, prompt):
        self.called = True
        self.last_prompt = prompt
        return "This answer is based on the supplied documents."


def test_answer_uses_retrieved_document_passages():
    passages = [
        {
            "source": "notes.txt",
            "content": "MyAIEngineer is an AI software engineering platform.",
        }
    ]

    retriever = FakeRetriever(passages)
    provider = FakeProvider()

    engine = GroundedAnswerer(retriever, provider)
    result = engine.answer("What is MyAIEngineer?")

    assert result.answer == (
        "This answer is based on the supplied documents."
    )
    assert result.sources == ["notes.txt"]
    assert result.used_knowledge is True
    assert provider.called is True
    assert "MyAIEngineer" in provider.last_prompt


def test_answer_does_not_call_provider_without_matching_documents():
    retriever = FakeRetriever([])
    provider = FakeProvider()

    engine = GroundedAnswerer(retriever, provider)
    result = engine.answer("What is quantum computing?")

    assert result.used_knowledge is False
    assert result.sources == []
    assert "could not find relevant information" in result.answer.lower()
    assert provider.called is False


def test_answer_removes_duplicate_source_names():
    passages = [
        {"source": "notes.txt", "content": "First passage."},
        {"source": "notes.txt", "content": "Second passage."},
        {"source": "guide.md", "content": "Third passage."},
    ]

    engine = GroundedAnswerer(
        FakeRetriever(passages),
        FakeProvider(),
    )

    result = engine.answer("Explain the project")

    assert result.sources == ["notes.txt", "guide.md"]


def test_answer_rejects_empty_question():
    engine = GroundedAnswerer(
        FakeRetriever([]),
        FakeProvider(),
    )

    with pytest.raises(ValueError, match="empty"):
        engine.answer("   ")


def test_answer_uses_configured_retrieval_limit():
    retriever = FakeRetriever([
        {"source": "notes.txt", "content": "Stored knowledge."}
    ])

    engine = GroundedAnswerer(
        retriever,
        FakeProvider(),
        limit=3,
    )

    engine.answer("Explain stored knowledge")

    assert retriever.last_limit == 3


def test_invalid_retrieval_limit_is_rejected():
    with pytest.raises(ValueError, match="positive"):
        GroundedAnswerer(
            FakeRetriever([]),
            FakeProvider(),
            limit=0,
        )
