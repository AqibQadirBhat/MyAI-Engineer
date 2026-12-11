from types import SimpleNamespace

from app.agent.recovery import diagnose_execution


class FakeRegistry:
    def __init__(self, tools):
        self.tools = tools

    def get(self, name):
        if name not in self.tools:
            raise KeyError(name)
        return self.tools[name]


def make_execution(error, tool_name="example"):
    return SimpleNamespace(
        steps=[
            SimpleNamespace(
                step_id="step-1",
                tool_name=tool_name,
                success=False,
                error=error,
            )
        ]
    )


def test_transient_failure_allows_retry_only_for_opted_in_tool():
    safe_registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=True)}
    )
    unsafe_registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=False)}
    )

    safe = diagnose_execution(
        make_execution("Connection timed out"), safe_registry
    )[0]
    unsafe = diagnose_execution(
        make_execution("Connection timed out"), unsafe_registry
    )[0]

    assert safe.category == "transient"
    assert safe.retry_permitted is True
    assert safe.recommended_action == "consider_controlled_retry"

    assert unsafe.retry_permitted is False
    assert unsafe.recommended_action == "stop_and_inspect"


def test_permission_failure_recommends_permission_check():
    registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=True)}
    )

    result = diagnose_execution(
        make_execution("PermissionError: access denied"), registry
    )[0]

    assert result.category == "permission"
    assert result.recommended_action == "check_permissions"


def test_missing_resource_recommends_resource_check():
    registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=False)}
    )

    result = diagnose_execution(
        make_execution("FileNotFoundError: missing file"), registry
    )[0]

    assert result.category == "missing_resource"
    assert result.recommended_action == "check_resource"


def test_invalid_input_recommends_correction():
    registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=False)}
    )

    result = diagnose_execution(
        make_execution("ValueError: invalid argument"), registry
    )[0]

    assert result.category == "invalid_input"
    assert result.recommended_action == "correct_input"


def test_unknown_tool_is_reported_safely():
    result = diagnose_execution(
        make_execution("Some failure", "missing_tool"),
        FakeRegistry({}),
    )[0]

    assert result.category == "tool_unavailable"
    assert result.retry_permitted is False


def test_successful_steps_are_ignored():
    execution = SimpleNamespace(
        steps=[
            SimpleNamespace(
                step_id="step-1",
                tool_name="example",
                success=True,
                error=None,
            )
        ]
    )

    result = diagnose_execution(execution, FakeRegistry({}))

    assert result == ()


def test_unknown_failure_requires_inspection():
    registry = FakeRegistry(
        {"example": SimpleNamespace(retry_safe=False)}
    )

    result = diagnose_execution(
        make_execution("Unexpected internal failure"), registry
    )[0]

    assert result.category == "unknown"
    assert result.recommended_action == "inspect_failure"
