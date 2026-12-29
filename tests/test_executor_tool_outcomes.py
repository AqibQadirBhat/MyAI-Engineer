from app.agent.executor import ToolExecutor
from app.agent.models import ExecutionPlan, PlanStep
from app.tools.base import Tool
from app.tools.registry import ToolRegistry


class StructuredResultTool(Tool):
    description = "Returns a structured success or failure result."

    def __init__(self, name, result):
        self._name = name
        self.result = result
        self.calls = 0

    @property
    def name(self):
        return self._name

    def execute(self, **kwargs):
        self.calls += 1
        return self.result


def make_plan(*tool_names):
    return ExecutionPlan(
        task_id="structured-result-test",
        goal="Check structured tool outcomes",
        steps=tuple(
            PlanStep(
                step_id=f"step-{index}",
                tool_name=name,
                arguments={},
            )
            for index, name in enumerate(tool_names, start=1)
        ),
    )


def test_structured_failure_marks_execution_failed():
    registry = ToolRegistry()
    tool = StructuredResultTool(
        "structured_result",
        {
            "success": False,
            "returncode": 1,
            "stderr": "Test suite failed",
        },
    )
    registry.register(tool)

    result = ToolExecutor(registry).execute(
        make_plan("structured_result")
    )

    assert result.status == "failed"
    assert len(result.steps) == 1
    assert result.steps[0].success is False
    assert "Test suite failed" in result.steps[0].error
    assert result.final_output is None


def test_structured_failure_stops_following_steps():
    registry = ToolRegistry()

    failing = StructuredResultTool(
        "failing_tool",
        {
            "success": False,
            "stderr": "Validation failed",
        },
    )
    following = StructuredResultTool(
        "following_tool",
        {
            "success": True,
            "value": "should not execute",
        },
    )

    registry.register(failing)
    registry.register(following)

    result = ToolExecutor(registry).execute(
        make_plan("failing_tool", "following_tool")
    )

    assert result.status == "failed"
    assert len(result.steps) == 1
    assert failing.calls == 1
    assert following.calls == 0


def test_structured_success_remains_successful():
    registry = ToolRegistry()
    tool = StructuredResultTool(
        "structured_result",
        {
            "success": True,
            "returncode": 0,
            "stdout": "2 passed",
        },
    )
    registry.register(tool)

    result = ToolExecutor(registry).execute(
        make_plan("structured_result")
    )

    assert result.status == "completed"
    assert result.steps[0].success is True
    assert result.final_output["stdout"] == "2 passed"


def test_result_without_success_field_remains_compatible():
    registry = ToolRegistry()
    tool = StructuredResultTool(
        "structured_result",
        {"value": 42},
    )
    registry.register(tool)

    result = ToolExecutor(registry).execute(
        make_plan("structured_result")
    )

    assert result.status == "completed"
    assert result.steps[0].success is True
