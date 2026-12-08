from fastapi.testclient import TestClient

from app.main import app
from app.api import routes
from app.ai.mock import MockProvider


def test_provider_health_endpoint(monkeypatch):
    monkeypatch.setattr(
        routes,
        "create_ai_provider",
        lambda: MockProvider(),
    )

    client = TestClient(app)
    response = client.get("/health/providers")

    assert response.status_code == 200

    data = response.json()["provider"]

    assert data["name"] == "mock"
    assert data["status"] == "available"


def test_provider_health_endpoint_handles_factory_error(monkeypatch):
    def fail():
        raise RuntimeError("Provider configuration error")

    monkeypatch.setattr(routes, "create_ai_provider", fail)

    client = TestClient(app)
    response = client.get("/health/providers")

    assert response.status_code == 200
    assert response.json()["provider"]["status"] == "error"
