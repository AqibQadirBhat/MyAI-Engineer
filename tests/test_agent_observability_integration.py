from app.agent.engine import AgentEngine
from app.tools.registry import ToolRegistry
from app.tools.calculator import CalculatorTool


def test_agent_engine_records_complete_execution_trace():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    engine = AgentEngine(registry)

    result = engine.run(
        goal="Calculate 125 multiplied by 8",
        actions=[
            {
                "tool_name": "calculator",
                "arguments": {"expression": "125 * 8"},
            }
        ],
    )

    assert result.execution.status == "completed"
    assert result.execution.final_output == 1000.0
    assert result.verification.valid is True

    trace = result.trace

    assert trace is not None
    assert trace["trace_id"]
    assert trace["status"] == "completed"
    assert trace["event_count"] >= 4

    event_types = [
        event["event_type"]
        for event in trace["events"]
    ]

    assert "agent_started" in event_types
    assert "plan_created" in event_types
    assert "tool_execution" in event_types
    assert "verification" in event_types


def test_agent_engine_trace_records_tool_failure():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    engine = AgentEngine(registry)

    result = engine.run(
        goal="Calculate an invalid expression",
        actions=[
            {
                "tool_name": "calculator",
                "arguments": {"expression": "10 / 0"},
            }
        ],
    )

    assert result.trace is not None
    assert result.trace["status"] == "failed"

    events = result.trace["events"]

    assert any(
        event["event_type"] == "tool_execution"
        and event["status"] == "failed"
        for event in events
    )


def test_agent_run_api_returns_execution_trace(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.api import routes

    registry = ToolRegistry()
    registry.register(CalculatorTool())

    engine = AgentEngine(registry)
    monkeypatch.setattr(routes, "agent_engine", engine)

    client = TestClient(app)

    response = client.post(
        "/agent/run",
        json={
            "goal": "Calculate 25 multiplied by 4",
            "actions": [
                {
                    "tool_name": "calculator",
                    "arguments": {"expression": "25 * 4"},
                }
            ],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["execution"]["final_output"] == 100.0
    assert data["trace"]["trace_id"]
    assert data["trace"]["status"] == "completed"
    assert data["trace"]["event_count"] >= 4


def test_trace_history_api(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.api import routes
    from app.agent.trace_store import TraceStore

    registry = ToolRegistry()
    registry.register(CalculatorTool())

    monkeypatch.setattr(
        routes,
        "agent_engine",
        AgentEngine(registry),
    )
    monkeypatch.setattr(
        routes,
        "trace_store",
        TraceStore(tmp_path / "api_traces.db"),
    )

    client = TestClient(app)

    run_response = client.post(
        "/agent/run",
        json={
            "goal": "Calculate 12 multiplied by 5",
            "actions": [
                {
                    "tool_name": "calculator",
                    "arguments": {"expression": "12 * 5"},
                }
            ],
        },
    )

    assert run_response.status_code == 200
    trace_id = run_response.json()["trace"]["trace_id"]

    list_response = client.get("/agent/traces")
    assert list_response.status_code == 200
    assert any(
        item["trace_id"] == trace_id
        for item in list_response.json()["traces"]
    )

    detail_response = client.get(f"/agent/traces/{trace_id}")
    assert detail_response.status_code == 200
    assert detail_response.json()["trace"]["trace_id"] == trace_id

    missing_response = client.get("/agent/traces/does-not-exist")
    assert missing_response.status_code == 404
