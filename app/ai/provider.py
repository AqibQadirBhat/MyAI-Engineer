from __future__ import annotations

from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Provider-independent interface for AI models."""

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Generate a response from a prompt."""
        raise NotImplementedError
