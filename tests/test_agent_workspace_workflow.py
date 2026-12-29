from app.agent.engine import AgentEngine
from app.tools.registry import ToolRegistry
from app.tools.workspace import (
    ListFilesTool,
    ReadFileTool,
    WriteFileTool,
    RunCommandTool,
)


def create_workspace_engine(root):
    registry = ToolRegistry()
    registry.register(ListFilesTool(root))
    registry.register(ReadFileTool(root))
    registry.register(WriteFileTool(root))
    registry.register(RunCommandTool(root))
    return AgentEngine(registry)


def test_agent_completes_real_workspace_engineering_workflow(tmp_path):
    engine = create_workspace_engine(tmp_path)

    result = engine.run(
        goal="Create a Python addition function, write tests, inspect it, and run pytest.",
        actions=[
            {
                "tool_name": "write_file",
                "arguments": {
                    "path": "math_utils.py",
                    "content": (
                        "def add(a, b):\n"
                        "    return a + b\n"
                    ),
                },
            },
            {
                "tool_name": "write_file",
                "arguments": {
                    "path": "test_math_utils.py",
                    "content": (
                        "from math_utils import add\n\n"
                        "def test_add_positive_numbers():\n"
                        "    assert add(2, 3) == 5\n\n"
                        "def test_add_negative_numbers():\n"
                        "    assert add(-2, -3) == -5\n"
                    ),
                },
            },
            {
                "tool_name": "read_file",
                "arguments": {
                    "path": "math_utils.py",
                },
            },
            {
                "tool_name": "run_command",
                "arguments": {
                    "command": "pytest -q",
                },
            },
        ],
    )

    assert result.success is True
    assert result.execution.status == "completed"
    assert result.verification.valid is True

    assert len(result.execution.steps) == 4
    assert all(step.success for step in result.execution.steps)

    inspected = result.execution.steps[2].output
    assert "def add(a, b)" in inspected["content"]

    test_result = result.execution.final_output
    assert test_result["success"] is True
    assert test_result["returncode"] == 0
    assert "2 passed" in test_result["stdout"]

    assert (tmp_path / "math_utils.py").is_file()
    assert (tmp_path / "test_math_utils.py").is_file()

    trace = result.trace
    assert trace is not None
    assert trace["status"] == "completed"

    tool_events = [
        event for event in trace["events"]
        if event["event_type"] == "tool_execution"
    ]
    assert len(tool_events) == 4
    assert all(event["status"] == "success" for event in tool_events)


def test_agent_stops_workspace_workflow_when_pytest_fails(tmp_path):
    engine = create_workspace_engine(tmp_path)

    result = engine.run(
        goal="Create a failing test and stop before the final file is written.",
        actions=[
            {
                "tool_name": "write_file",
                "arguments": {
                    "path": "test_failure.py",
                    "content": (
                        "def test_intentional_failure():\n"
                        "    assert 2 + 2 == 5\n"
                    ),
                },
            },
            {
                "tool_name": "run_command",
                "arguments": {
                    "command": "pytest -q",
                },
            },
            {
                "tool_name": "write_file",
                "arguments": {
                    "path": "should_not_exist.txt",
                    "content": "This step must never execute.",
                },
            },
        ],
    )

    assert result.success is False
    assert result.execution.status == "failed"
    assert result.verification.valid is True

    assert len(result.execution.steps) == 2
    assert result.execution.steps[0].success is True
    assert result.execution.steps[1].success is False

    failed_output = result.execution.steps[1].output
    assert failed_output["success"] is False
    assert failed_output["returncode"] != 0
    assert "failed" in failed_output["stdout"].lower()

    assert not (tmp_path / "should_not_exist.txt").exists()

    assert result.trace is not None
    assert result.trace["status"] == "failed"

    tool_events = [
        event for event in result.trace["events"]
        if event["event_type"] == "tool_execution"
    ]
    assert len(tool_events) == 2
    assert tool_events[-1]["status"] == "failed"
