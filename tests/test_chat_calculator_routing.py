from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_routes_natural_language_calculation():
    response = client.post(
        "/chat",
        json={
            "message": "Calculate 125 multiplied by 8.",
            "conversation_id": str(uuid4()),
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "1000" in data["response"]
    assert data["sources"] == []
    assert data["used_knowledge"] is False


def test_chat_routes_direct_math_expression():
    response = client.post(
        "/chat",
        json={
            "message": "125 * 8",
            "conversation_id": str(uuid4()),
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "1000" in data["response"]
    assert data["sources"] == []
    assert data["used_knowledge"] is False
