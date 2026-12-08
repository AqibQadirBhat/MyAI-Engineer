import pytest

from app.ai.factory import create_ai_provider
from app.ai.mock import MockProvider
from app.ai.ollama import OllamaProvider


def test_provider_disabled_by_default(monkeypatch):
    monkeypatch.delenv("MYAIENGINEER_AI_PROVIDER", raising=False)
    assert create_ai_provider() is None


def test_mock_provider_selection(monkeypatch):
    monkeypatch.setenv("MYAIENGINEER_AI_PROVIDER", "mock")
    assert isinstance(create_ai_provider(), MockProvider)


def test_ollama_provider_selection(monkeypatch):
    monkeypatch.setenv("MYAIENGINEER_AI_PROVIDER", "ollama")
    provider = create_ai_provider()

    assert isinstance(provider, OllamaProvider)
    assert provider.model == "qwen3:1.7b"


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        create_ai_provider("unknown")
