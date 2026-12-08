from __future__ import annotations

from collections.abc import Mapping, Sequence
from uuid import uuid4

from app.tools.registry import ToolRegistry
from app.agent.models import ExecutionPlan, PlanStep


class PlanningError(ValueError):
    """Raised when a task plan is invalid."""


class DeterministicPlanner:
    """Build validated plans using explicitly requested tools."""

    MAX_STEPS = 10

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def _validate_type(self, name, value, expected_type):
        checks = {
            "string": lambda v: isinstance(v, str),
            "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "boolean": lambda v: isinstance(v, bool),
            "object": lambda v: isinstance(v, dict),
            "array": lambda v: isinstance(v, list),
            "any": lambda v: True,
        }

        check = checks.get(expected_type.lower())

        if check is None:
            raise PlanningError(
                f"Unsupported parameter type '{expected_type}' for '{name}'"
            )

        if not check(value):
            raise PlanningError(
                f"Invalid type for parameter '{name}'; expected {expected_type}"
            )

    def create_plan(
        self,
        goal: str,
        actions: Sequence[Mapping],
    ) -> ExecutionPlan:

        if not isinstance(goal, str) or not goal.strip():
            raise PlanningError("Task goal cannot be empty")

        if not isinstance(actions, (list, tuple)) or not actions:
            raise PlanningError("At least one action is required")

        if len(actions) > self.MAX_STEPS:
            raise PlanningError(
                f"Maximum allowed steps: {self.MAX_STEPS}"
            )

        steps = []

        for index, action in enumerate(actions, start=1):

            if not isinstance(action, Mapping):
                raise PlanningError("Each action must be a mapping")

            if set(action) - {"tool_name", "arguments"}:
                raise PlanningError("Action contains unsupported fields")

            tool_name = action.get("tool_name")
            arguments = action.get("arguments", {})

            if not isinstance(tool_name, str) or not tool_name.strip():
                raise PlanningError("A valid tool_name is required")

            if not isinstance(arguments, dict):
                raise PlanningError("Tool arguments must be a dictionary")

            try:
                tool = self.registry.get(tool_name)
            except KeyError as exc:
                raise PlanningError(
                    f"Unknown tool: {tool_name}"
                ) from exc

            parameters = {
                parameter.name: parameter
                for parameter in tool.schema.parameters
            }

            unknown = set(arguments) - set(parameters)

            if unknown:
                raise PlanningError(
                    f"Unknown arguments for {tool_name}: {sorted(unknown)}"
                )

            for name, parameter in parameters.items():

                if parameter.required and name not in arguments:
                    raise PlanningError(
                        f"Missing required argument '{name}' for {tool_name}"
                    )

                if name in arguments:
                    self._validate_type(
                        name,
                        arguments[name],
                        parameter.type,
                    )

            steps.append(
                PlanStep(
                    step_id=f"step_{index}",
                    tool_name=tool_name,
                    arguments=dict(arguments),
                )
            )

        return ExecutionPlan(
            task_id=uuid4().hex,
            goal=goal.strip(),
            steps=tuple(steps),
        )
