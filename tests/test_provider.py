from app.ai.provider import AIProvider


class FakeProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        return f"FAKE RESPONSE: {prompt}"


def test_provider_interface():
    provider = FakeProvider()

    result = provider.generate("Hello")

    assert result == "FAKE RESPONSE: Hello"
