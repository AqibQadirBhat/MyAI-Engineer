from app.ai.mock import MockProvider


def test_mock_provider():
    provider = MockProvider()
    result = provider.generate("Hello MyAIEngineer")
    assert result == "[MOCK AI RESPONSE] Hello MyAIEngineer"
