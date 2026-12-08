from types import SimpleNamespace
from urllib.error import URLError

from app.ai.health import ProviderHealthManager


def test_no_provider():
    result = ProviderHealthManager().check(None)
    assert result.status == "unavailable"


def test_mock_provider():
    provider = type("MockProvider", (), {})()
    result = ProviderHealthManager().check(provider)
    assert result.status == "available"


def test_openai_provider():
    provider = type(
        "OpenAIProvider", (), {"model": "gpt-5"}
    )()
    result = ProviderHealthManager().check(provider)
    assert result.status == "configured"
    assert result.model == "gpt-5"


def test_ollama_available(monkeypatch):
    provider = type(
        "OllamaProvider",
        (),
        {"model": "qwen3:1.7b", "base_url": "http://localhost:11434"},
    )()

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.ai.health.urlopen",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = ProviderHealthManager().check(provider)

    assert result.status == "available"
    assert result.model == "qwen3:1.7b"


def test_ollama_unavailable(monkeypatch):
    provider = type(
        "OllamaProvider",
        (),
        {"model": "qwen3:1.7b", "base_url": "http://localhost:11434"},
    )()

    def failed_connection(*args, **kwargs):
        raise URLError("Connection refused")

    monkeypatch.setattr(
        "app.ai.health.urlopen",
        failed_connection,
    )

    result = ProviderHealthManager().check(provider)

    assert result.status == "unavailable"


def test_unknown_provider():
    provider = type("CustomProvider", (), {})()
    result = ProviderHealthManager().check(provider)
    assert result.status == "unknown"
