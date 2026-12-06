import pytest

from app.rag.context import build_rag_prompt


def test_prompt_includes_question_and_document_content():
    prompt = build_rag_prompt(
        "What is Python?",
        [
            {
                "source": "python.txt",
                "content": "Python is a programming language.",
            }
        ],
    )

    assert "What is Python?" in prompt
    assert "Python is a programming language." in prompt
    assert "python.txt" in prompt


def test_prompt_includes_source_number():
    prompt = build_rag_prompt(
        "Explain AI",
        [
            {
                "source": "ai.txt",
                "content": "AI uses intelligent systems.",
            }
        ],
    )

    assert "[1]" in prompt
    assert "ai.txt" in prompt


def test_prompt_handles_no_relevant_documents():
    prompt = build_rag_prompt("Explain quantum computing", [])

    assert "NO RELEVANT DOCUMENT PASSAGES WERE FOUND" in prompt
    assert "do not invent" in prompt.lower()


def test_empty_question_is_rejected():
    with pytest.raises(ValueError, match="Question"):
        build_rag_prompt(" ", [])


def test_invalid_context_limit_is_rejected():
    with pytest.raises(ValueError, match="positive"):
        build_rag_prompt("Hello", [], max_context_chars=0)


def test_context_length_is_limited():
    prompt = build_rag_prompt(
        "Explain this",
        [{"source": "notes.txt", "content": "A" * 100}],
        max_context_chars=20,
    )

    assert "A" * 20 in prompt
    assert "A" * 21 not in prompt
