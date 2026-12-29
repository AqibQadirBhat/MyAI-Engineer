from app.agent.engine import AgentEngine
from app.tools.base import Tool
from app.tools.registry import ToolRegistry
from app.tools.schema import ToolSchema


class FailedValidationTool(Tool):
    name = "failed_validation"
    description = "Simulates a test command that exits unsuccessfully."

    @property
    def schema(self):
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(),
        )

    def execute(self, **kwargs):
        return {
            "success": False,
            "returncode": 1,
            "stdout": "1 failed",
            "stderr": "AssertionError: expected 5, got 4",
        }


class MustNotRunTool(Tool):
    name = "must_not_run"
    description = "Detects incorrect execution after failure."

    def __init__(self):
        self.calls = 0

    @property
    def schema(self):
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(),
        )

    def execute(self, **kwargs):
        self.calls += 1
        return {"success": True}


def test_agent_engine_reports_structured_failure_truthfully():
    registry = ToolRegistry()
    registry.register(FailedValidationTool())

    engine = AgentEngine(registry)

    result = engine.run(
        goal="Run validation and report its outcome",
        actions=[
            {
                "tool_name": "failed_validation",
                "arguments": {},
            }
        ],
    )

    assert result.success is False
    assert result.execution.status == "failed"
    assert result.execution.final_output is None

    assert len(result.execution.steps) == 1

    step = result.execution.steps[0]
    assert step.success is False
    assert "AssertionError" in step.error
    assert step.output["returncode"] == 1

    # Verification is valid because the failure was reported accurately.
    assert result.verification.valid is True
    assert result.verification.issues == ()

    trace = result.trace
    assert trace is not None
    assert trace["status"] == "failed"

    tool_events = [
        event
        for event in trace["events"]
        if event["event_type"] == "tool_execution"
    ]

    assert len(tool_events) == 1
    assert tool_events[0]["status"] == "failed"
    assert "AssertionError" in tool_events[0]["message"]

    verification_events = [
        event
        for event in trace["events"]
        if event["event_type"] == "verification"
    ]

    assert len(verification_events) == 1
    assert verification_events[0]["status"] == "success"


def test_agent_engine_does_not_execute_steps_after_structured_failure():
    registry = ToolRegistry()
    registry.register(FailedValidationTool())

    following_tool = MustNotRunTool()
    registry.register(following_tool)

    engine = AgentEngine(registry)

    result = engine.run(
        goal="Validate before continuing",
        actions=[
            {
                "tool_name": "failed_validation",
                "arguments": {},
            },
            {
                "tool_name": "must_not_run",
                "arguments": {},
            },
        ],
    )

    assert result.success is False
    assert result.execution.status == "failed"
    assert len(result.execution.steps) == 1
    assert following_tool.calls == 0
    assert result.trace["status"] == "failed"
