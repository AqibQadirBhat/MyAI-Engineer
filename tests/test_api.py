import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.memory.store import MemoryStore
from app.api import routes


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = MemoryStore(tmp_path / "memory.db")
    monkeypatch.setattr(routes, "memory_store", store)
    return TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_tools(client):
    response = client.get("/tools")
    assert response.status_code == 200
    assert response.json()["tools"][0]["name"] == "calculator"


def test_calculator_api(client):
    response = client.post(
        "/tools/calculator",
        json={"expression": "12 * 3"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == 36.0


def test_invalid_expression(client):
    response = client.post(
        "/tools/calculator",
        json={"expression": "hello"},
    )
    assert response.status_code == 400


def test_division_by_zero(client):
    response = client.post(
        "/tools/calculator",
        json={"expression": "10 / 0"},
    )
    assert response.status_code == 400


def test_empty_expression(client):
    response = client.post(
        "/tools/calculator",
        json={"expression": ""},
    )
    assert response.status_code == 422


def test_missing_expression(client):
    response = client.post("/tools/calculator", json={})
    assert response.status_code == 422


def test_chat_api(client):
    response = client.post(
        "/chat",
        json={"message": "Hello MyAIEngineer"},
    )
    assert response.status_code == 200

    data = response.json()
    assert data["response"].startswith("[MOCK AI RESPONSE] ")
    assert "You are MyAIEngineer" in data["response"]
    assert "Hello MyAIEngineer" in data["response"]
    assert data["conversation_id"]


def test_chat_empty_message(client):
    response = client.post("/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_ui_homepage(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "MyAIEngineer" in response.text
    assert "message-input" in response.text


def test_chat_saves_messages(client):
    response = client.post("/chat", json={"message": "Remember this"})
    conversation_id = response.json()["conversation_id"]

    history = client.get(f"/chat/{conversation_id}")

    assert history.status_code == 200
    messages = history.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Remember this"
    assert messages[1]["role"] == "assistant"


def test_chat_reuses_conversation(client):
    first = client.post("/chat", json={"message": "First message"})
    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/chat",
        json={
            "message": "Second message",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200
    assert second.json()["conversation_id"] == conversation_id

    history = client.get(f"/chat/{conversation_id}")
    assert len(history.json()["messages"]) == 4


def test_conversations_are_isolated(client):
    first = client.post("/chat", json={"message": "Conversation one"})
    second = client.post("/chat", json={"message": "Conversation two"})

    first_id = first.json()["conversation_id"]
    second_id = second.json()["conversation_id"]

    assert first_id != second_id

    first_history = client.get(f"/chat/{first_id}").json()
    second_history = client.get(f"/chat/{second_id}").json()

    assert len(first_history["messages"]) == 2
    assert len(second_history["messages"]) == 2
