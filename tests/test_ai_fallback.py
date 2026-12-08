import pytest

from app.ai.fallback import (
    FallbackAIProvider,
    ProviderFallbackError,
)
from app.ai.provider import AIProvider


class WorkingProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        return f"SUCCESS: {prompt}"


class FailingProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        raise RuntimeError("Provider unavailable")


class EmptyProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        return ""


def test_primary_provider_succeeds():
    fallback = FallbackAIProvider([
        WorkingProvider(),
        FailingProvider(),
    ])

    assert fallback.generate("Hello") == "SUCCESS: Hello"
    assert len(fallback.attempts) == 1
    assert fallback.active_provider == "WorkingProvider"


def test_fallback_provider_succeeds():
    fallback = FallbackAIProvider([
        FailingProvider(),
        WorkingProvider(),
    ])

    assert fallback.generate("Hello") == "SUCCESS: Hello"
    assert len(fallback.attempts) == 2
    assert fallback.attempts[0].success is False
    assert fallback.attempts[1].success is True


def test_all_providers_fail():
    fallback = FallbackAIProvider([
        FailingProvider(),
        FailingProvider(),
    ])

    with pytest.raises(ProviderFallbackError):
        fallback.generate("Hello")


def test_empty_response_triggers_fallback():
    fallback = FallbackAIProvider([
        EmptyProvider(),
        WorkingProvider(),
    ])

    assert fallback.generate("Hello") == "SUCCESS: Hello"
    assert fallback.attempts[0].success is False


def test_empty_provider_list_is_rejected():
    with pytest.raises(ValueError):
        FallbackAIProvider([])
