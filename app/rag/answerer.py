from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.rag.context import build_rag_prompt


class Retriever(Protocol):
    def search(self, query: str, limit: int = 5) -> list[dict]:
        ...


class TextGenerator(Protocol):
    def generate(self, prompt: str) -> str:
        ...


@dataclass(frozen=True)
class GroundedAnswer:
    answer: str
    sources: list[str]
    used_knowledge: bool


class GroundedAnswerer:
    """Generate answers using retrieved document passages."""

    def __init__(
        self,
        retriever: Retriever,
        provider: TextGenerator,
        limit: int = 5,
        max_context_chars: int = 6000,
    ):
        if limit <= 0:
            raise ValueError("Limit must be positive")

        if max_context_chars <= 0:
            raise ValueError("Maximum context size must be positive")

        self.retriever = retriever
        self.provider = provider
        self.limit = limit
        self.max_context_chars = max_context_chars

    def answer(self, question: str) -> GroundedAnswer:
        if not question or not question.strip():
            raise ValueError("Question cannot be empty")

        passages = self.retriever.search(
            question.strip(),
            limit=self.limit,
        )

        if not passages:
            return GroundedAnswer(
                answer=(
                    "I could not find relevant information in the "
                    "stored documents to answer this question."
                ),
                sources=[],
                used_knowledge=False,
            )

        prompt = build_rag_prompt(
            question.strip(),
            passages,
            max_context_chars=self.max_context_chars,
        )

        response = self.provider.generate(prompt)

        sources = list(dict.fromkeys(
            passage["source"]
            for passage in passages
            if passage.get("source")
        ))

        return GroundedAnswer(
            answer=response,
            sources=sources,
            used_knowledge=True,
        )
