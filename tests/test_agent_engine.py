import pytest

from app.agent.engine import AgentEngine
from app.agent.planner import PlanningError
from app.tools.calculator import CalculatorTool
from app.tools.registry import ToolRegistry


@pytest.fixture
def engine():
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    return AgentEngine(registry)


def test_engine_executes_calculator(engine):
    result = engine.run(
        "Calculate ten plus five",
        [
            {
                "tool_name": "calculator",
                "arguments": {"expression": "10 + 5"},
            }
        ],
    )

    assert result.success is True
    assert result.execution.final_output == 15.0
    assert result.execution.status == "completed"
    assert result.verification.valid is True


def test_engine_rejects_unknown_tool(engine):
    with pytest.raises(PlanningError):
        engine.run(
            "Unknown task",
            [{"tool_name": "unknown", "arguments": {}}],
        )


def test_engine_rejects_missing_argument(engine):
    with pytest.raises(PlanningError):
        engine.run(
            "Calculate",
            [{"tool_name": "calculator", "arguments": {}}],
        )


def test_engine_rejects_invalid_argument_type(engine):
    with pytest.raises(PlanningError):
        engine.run(
            "Calculate",
            [
                {
                    "tool_name": "calculator",
                    "arguments": {"expression": 123},
                }
            ],
        )


def test_engine_stops_after_execution_failure(engine):
    result = engine.run(
        "Execute two calculations",
        [
            {
                "tool_name": "calculator",
                "arguments": {"expression": "invalid"},
            },
            {
                "tool_name": "calculator",
                "arguments": {"expression": "10 + 5"},
            },
        ],
    )

    assert result.success is False
    assert result.execution.status == "failed"
    assert len(result.execution.steps) == 1
    assert result.execution.steps[0].success is False
    assert result.verification.valid is True


def test_engine_rejects_empty_plan(engine):
    with pytest.raises(PlanningError):
        engine.run("Empty task", [])


def test_engine_supports_multiple_steps(engine):
    result = engine.run(
        "Perform two calculations",
        [
            {
                "tool_name": "calculator",
                "arguments": {"expression": "10 + 5"},
            },
            {
                "tool_name": "calculator",
                "arguments": {"expression": "20 * 2"},
            },
        ],
    )

    assert result.success is True
    assert len(result.execution.steps) == 2
    assert result.execution.final_output == 40.0


def test_engine_runs_natural_language_goal():
    import json

    from app.ai.provider import AIProvider

    class FixedProvider(AIProvider):
        def generate(self, prompt: str) -> str:
            return json.dumps({
                "actions": [
                    {
                        "tool_name": "calculator",
                        "arguments": {"expression": "10 + 5"},
                    }
                ]
            })

    registry = ToolRegistry()
    registry.register(CalculatorTool())

    engine = AgentEngine(registry, provider=FixedProvider())
    result = engine.run_natural_language("Calculate ten plus five")

    assert result.success is True
    assert result.execution.final_output == 15.0
    assert result.verification.valid is True


def test_natural_language_requires_provider():
    engine = AgentEngine(ToolRegistry())

    with pytest.raises(PlanningError):
        engine.run_natural_language("Calculate ten plus five")
