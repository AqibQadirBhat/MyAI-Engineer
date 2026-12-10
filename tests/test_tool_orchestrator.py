from app.agent.tool_orchestrator import ToolOrchestrator


class FakeRegistry:
    def __init__(self):
        self.calls = []

    def execute(self, name, **kwargs):
        self.calls.append((name, kwargs))
        return {"tool": name, "arguments": kwargs}


def test_calculation_is_routed_to_calculator():
    registry = FakeRegistry()
    result = ToolOrchestrator(registry).route("Calculate 125 multiplied by 8")

    assert registry.calls == [
        ("calculator", {"expression": "125 * 8"})
    ]
    assert "125 * 8" in result


def test_direct_math_expression_is_routed():
    registry = FakeRegistry()
    ToolOrchestrator(registry).route("125 * 8")

    assert registry.calls[0] == (
        "calculator",
        {"expression": "125 * 8"},
    )


def test_project_analysis_is_routed():
    registry = FakeRegistry()
    ToolOrchestrator(registry).route("Analyze this project")

    assert registry.calls == [("project_intelligence", {})]


def test_file_read_is_routed():
    registry = FakeRegistry()
    ToolOrchestrator(registry).route("Read README.md")

    assert registry.calls == [
        ("read_file", {"path": "README.md"})
    ]


def test_file_listing_is_routed():
    registry = FakeRegistry()
    ToolOrchestrator(registry).route("List project files")

    assert registry.calls == [
        ("list_files", {"path": "."})
    ]


def test_unmatched_message_falls_back_to_normal_chat():
    registry = FakeRegistry()
    result = ToolOrchestrator(registry).route(
        "Explain the purpose of artificial intelligence"
    )

    assert result is None
    assert registry.calls == []


def test_tool_errors_are_returned_without_crashing():
    class BrokenRegistry:
        def execute(self, name, **kwargs):
            raise ValueError("test failure")

    result = ToolOrchestrator(BrokenRegistry()).route("Read README.md")

    assert "ValueError" in result
    assert "test failure" in result
