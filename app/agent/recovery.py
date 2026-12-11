from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RecoveryDecision:
    step_id: str
    tool_name: str
    category: str
    recommended_action: str
    retry_permitted: bool
    explanation: str


_TRANSIENT_ERRORS = (
    "timeout",
    "timed out",
    "temporarily unavailable",
    "connection reset",
    "connection refused",
    "rate limit",
    "429",
    "502",
    "503",
    "504",
)

_PERMISSION_ERRORS = (
    "permissionerror",
    "permission denied",
    "access denied",
    "not authorized",
    "unauthorized",
)

_MISSING_ERRORS = (
    "filenotfounderror",
    "no such file",
    "does not exist",
    "not found",
)

_INPUT_ERRORS = (
    "valueerror",
    "typeerror",
    "validationerror",
    "invalid argument",
    "missing required",
)


def diagnose_execution(
    execution: Any,
    registry: Any,
) -> tuple[RecoveryDecision, ...]:
    """Diagnose failed execution steps without executing them again."""
    decisions = []

    for step in execution.steps:
        if step.success:
            continue

        error = (step.error or "Unknown execution failure").lower()

        try:
            tool = registry.get(step.tool_name)
            retry_safe = getattr(tool, "retry_safe", False) is True
        except (KeyError, ValueError):
            tool = None
            retry_safe = False

        if tool is None:
            category = "tool_unavailable"
            action = "inspect_tool_registration"
            explanation = "The failed tool is not available in the registry."

        elif any(marker in error for marker in _PERMISSION_ERRORS):
            category = "permission"
            action = "check_permissions"
            explanation = "Resolve the access or permission problem before continuing."

        elif any(marker in error for marker in _MISSING_ERRORS):
            category = "missing_resource"
            action = "check_resource"
            explanation = "Check the referenced file, path, or resource."

        elif any(marker in error for marker in _INPUT_ERRORS):
            category = "invalid_input"
            action = "correct_input"
            explanation = "Correct the arguments or input before retrying."

        elif any(marker in error for marker in _TRANSIENT_ERRORS):
            category = "transient"
            action = (
                "consider_controlled_retry"
                if retry_safe
                else "stop_and_inspect"
            )
            explanation = (
                "A transient failure occurred. The tool explicitly permits "
                "controlled retries."
                if retry_safe
                else "A transient failure occurred, but this tool has not "
                "explicitly opted into retries."
            )

        else:
            category = "unknown"
            action = "inspect_failure"
            explanation = "The failure needs inspection before another attempt."

        decisions.append(
            RecoveryDecision(
                step_id=step.step_id,
                tool_name=step.tool_name,
                category=category,
                recommended_action=action,
                retry_permitted=retry_safe,
                explanation=explanation,
            )
        )

    return tuple(decisions)
