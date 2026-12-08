import json

from fastapi.testclient import TestClient

from app.main import app
from app.api import routes
from app.agent.engine import AgentEngine
from app.tools.registry import ToolRegistry
from app.tools.calculator import CalculatorTool


class FixedTestProvider:
    """Returns a predictable tool plan without external API calls."""

    def generate(self, prompt: str) -> str:
        return json.dumps({
            "actions": [
                {
                    "tool_name": "calculator",
                    "arguments": {"expression": "125 * 8"}
                }
            ]
        })


def test_natural_language_agent_api_executes_and_verifies(monkeypatch):
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    engine = AgentEngine(
        registry,
        provider=FixedTestProvider(),
    )

    monkeypatch.setattr(routes, "agent_engine", engine)

    client = TestClient(app)

    response = client.post(
        "/agent/run-natural-language",
        json={"goal": "Calculate 125 multiplied by 8"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["execution"]["status"] == "completed"
    assert data["execution"]["final_output"] == 1000.0
    assert data["verification"]["valid"] is True
    assert len(data["execution"]["steps"]) == 1
    assert data["execution"]["steps"][0]["success"] is True
