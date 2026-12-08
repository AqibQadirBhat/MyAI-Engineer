from app.api.schemas import ChatResponse


def test_chat_response_includes_source_attribution():
    result = ChatResponse(
        conversation_id="test-conversation",
        response="Grounded answer",
        sources=["notes.txt", "guide.md"],
        used_knowledge=True,
    )

    assert result.sources == ["notes.txt", "guide.md"]
    assert result.used_knowledge is True


def test_chat_response_defaults_without_sources():
    result = ChatResponse(
        conversation_id="test-conversation",
        response="General answer",
    )

    assert result.sources == []
    assert result.used_knowledge is False
