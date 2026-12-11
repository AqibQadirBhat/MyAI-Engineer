import pytest

from app.agent.executor import ToolExecutor
from app.agent.models import ExecutionPlan, PlanStep
from app.tools.base import Tool
from app.tools.registry import ToolRegistry


class FlakyTool(Tool):
    name = "flaky"
    description = "Fails once, then succeeds."
    retry_safe = True

    def __init__(self):
        self.calls = 0

    def execute(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("Temporary failure")
        return "recovered"


class UnsafeFlakyTool(Tool):
    name = "unsafe_flaky"
    description = "Must not be retried."

    def __init__(self):
        self.calls = 0

    def execute(self, **kwargs):
        self.calls += 1
        raise RuntimeError("Operation failed")


def make_plan(tool_name):
    return ExecutionPlan(
        task_id="retry-test",
        goal="Test controlled retries",
        steps=(
            PlanStep(
                step_id="step-1",
                tool_name=tool_name,
                arguments={},
            ),
        ),
    )


def test_retry_safe_tool_retries_once():
    registry = ToolRegistry()
    tool = FlakyTool()
    registry.register(tool)

    result = ToolExecutor(registry).execute(make_plan("flaky"))

    assert result.status == "completed"
    assert result.final_output == "recovered"
    assert len(result.steps) == 1
    assert result.steps[0].success is True
    assert tool.calls == 2


def test_tool_is_not_retried_by_default():
    registry = ToolRegistry()
    tool = UnsafeFlakyTool()
    registry.register(tool)

    result = ToolExecutor(registry).execute(make_plan("unsafe_flaky"))

    assert result.status == "failed"
    assert len(result.steps) == 1
    assert result.steps[0].success is False
    assert tool.calls == 1


def test_retry_limit_can_be_disabled():
    registry = ToolRegistry()
    tool = FlakyTool()
    registry.register(tool)

    result = ToolExecutor(registry, max_retries=0).execute(
        make_plan("flaky")
    )

    assert result.status == "failed"
    assert tool.calls == 1


def test_negative_retry_limit_is_rejected():
    with pytest.raises(ValueError):
        ToolExecutor(ToolRegistry(), max_retries=-1)
