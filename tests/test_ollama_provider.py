import json

from app.ai.ollama import OllamaProvider


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b'{"response": "Ollama is working"}'


def test_ollama_provider_sends_prompt(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("app.ai.ollama.urlopen", fake_urlopen)

    provider = OllamaProvider()
    result = provider.generate("Say hello")

    assert result == "Ollama is working"
    assert captured["url"] == "http://localhost:11434/api/generate"
    assert captured["payload"]["model"] == "qwen3:1.7b"
    assert captured["payload"]["prompt"] == "Say hello"
    assert captured["payload"]["stream"] is False
