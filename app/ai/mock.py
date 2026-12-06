from __future__ import annotations

from app.ai.provider import AIProvider


class MockProvider(AIProvider):
    """Deterministic provider for development and testing."""

    def generate(self, prompt: str) -> str:
        return f"[MOCK AI RESPONSE] {prompt}"
