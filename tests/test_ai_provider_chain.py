from app.ai.factory import create_ai_provider_chain
from app.ai.fallback import FallbackAIProvider
from app.ai.mock import MockProvider


def test_provider_chain_uses_primary(monkeypatch):
    monkeypatch.setenv("MYAIENGINEER_AI_PROVIDER", "mock")
    monkeypatch.delenv("MYAIENGINEER_AI_FALLBACKS", raising=False)

    provider = create_ai_provider_chain()

    assert isinstance(provider, MockProvider)


def test_provider_chain_supports_fallbacks(monkeypatch):
    monkeypatch.setenv("MYAIENGINEER_AI_PROVIDER", "mock")
    monkeypatch.setenv("MYAIENGINEER_AI_FALLBACKS", "mock")

    provider = create_ai_provider_chain()

    assert isinstance(provider, MockProvider)


def test_provider_chain_can_be_disabled(monkeypatch):
    monkeypatch.setenv("MYAIENGINEER_AI_PROVIDER", "none")
    monkeypatch.delenv("MYAIENGINEER_AI_FALLBACKS", raising=False)

    assert create_ai_provider_chain() is None
