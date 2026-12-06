from app.memory.store import MemoryStore


def test_save_and_retrieve_messages(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    store.save_message("chat-1", "user", "Hello")
    store.save_message("chat-1", "assistant", "Welcome!")

    messages = store.get_messages("chat-1")

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Welcome!"


def test_memory_persists_between_instances(tmp_path):
    db_path = tmp_path / "memory.db"

    first_store = MemoryStore(db_path)
    first_store.save_message("chat-1", "user", "Remember this")

    second_store = MemoryStore(db_path)

    messages = second_store.get_messages("chat-1")

    assert len(messages) == 1
    assert messages[0]["content"] == "Remember this"


def test_conversations_are_isolated(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    store.save_message("chat-1", "user", "First conversation")
    store.save_message("chat-2", "user", "Second conversation")

    first = store.get_messages("chat-1")
    second = store.get_messages("chat-2")

    assert len(first) == 1
    assert len(second) == 1
    assert first[0]["content"] == "First conversation"
    assert second[0]["content"] == "Second conversation"


def test_invalid_role_is_rejected(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    try:
        store.save_message("chat-1", "system", "Invalid role")
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_empty_message_is_rejected(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    try:
        store.save_message("chat-1", "user", " ")
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_empty_conversation_id_is_rejected(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    try:
        store.save_message(" ", "user", "Hello")
        assert False, "Expected ValueError"
    except ValueError:
        pass
