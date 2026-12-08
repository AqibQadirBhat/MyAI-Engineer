import json

import pytest

from app.ai.provider import AIProvider
from app.agent.ai_planner import AIPlanner
from app.agent.planner import PlanningError
from app.tools.calculator import CalculatorTool
from app.tools.registry import ToolRegistry


class FixedProvider(AIProvider):
    def __init__(self, response: str):
        self.response = response

    def generate(self, prompt: str) -> str:
        return self.response


@pytest.fixture
def registry():
    tools = ToolRegistry()
    tools.register(CalculatorTool())
    return tools


def test_ai_planner_creates_valid_plan(registry):
    response = json.dumps({
        "actions": [
            {
                "tool_name": "calculator",
                "arguments": {"expression": "10 + 5"},
            }
        ]
    })

    planner = AIPlanner(FixedProvider(response), registry)
    plan = planner.create_plan("Calculate ten plus five")

    assert plan.goal == "Calculate ten plus five"
    assert len(plan.steps) == 1
    assert plan.steps[0].tool_name == "calculator"


def test_ai_planner_rejects_invalid_json(registry):
    planner = AIPlanner(FixedProvider("not valid JSON"), registry)

    with pytest.raises(PlanningError):
        planner.create_plan("Calculate ten plus five")


def test_ai_planner_rejects_unknown_tool(registry):
    response = json.dumps({
        "actions": [
            {
                "tool_name": "unknown",
                "arguments": {},
            }
        ]
    })

    planner = AIPlanner(FixedProvider(response), registry)

    with pytest.raises(PlanningError):
        planner.create_plan("Do something")


def test_ai_planner_rejects_missing_arguments(registry):
    response = json.dumps({
        "actions": [
            {
                "tool_name": "calculator",
                "arguments": {},
            }
        ]
    })

    planner = AIPlanner(FixedProvider(response), registry)

    with pytest.raises(PlanningError):
        planner.create_plan("Calculate something")


def test_ai_planner_rejects_extra_fields(registry):
    response = json.dumps({
        "actions": [],
        "execute_code": "unsafe",
    })

    planner = AIPlanner(FixedProvider(response), registry)

    with pytest.raises(PlanningError):
        planner.create_plan("Do something")
