from __future__ import annotations

from app.tools.registry import ToolRegistry
from app.agent.models import ExecutionPlan, ExecutionReport, StepResult


class ToolExecutor:
    """Execute validated plans using the registered tools."""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def execute(self, plan: ExecutionPlan) -> ExecutionReport:

        results = []
        final_output = None
        status = "completed"

        for step in plan.steps:

            try:
                output = self.registry.execute(
                    step.tool_name,
                    **step.arguments,
                )

                results.append(
                    StepResult(
                        step_id=step.step_id,
                        tool_name=step.tool_name,
                        success=True,
                        output=output,
                    )
                )

                final_output = output

            except Exception as exc:
                results.append(
                    StepResult(
                        step_id=step.step_id,
                        tool_name=step.tool_name,
                        success=False,
                        error=f"{type(exc).__name__}: {exc}",
                    )
                )

                status = "failed"
                final_output = None
                break

        return ExecutionReport(
            task_id=plan.task_id,
            goal=plan.goal,
            status=status,
            steps=tuple(results),
            final_output=final_output,
        )
