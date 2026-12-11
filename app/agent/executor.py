from __future__ import annotations

from app.tools.registry import ToolRegistry
from app.agent.models import ExecutionPlan, ExecutionReport, StepResult


class ToolExecutor:
    """Execute validated plans using registered tools."""

    def __init__(
        self,
        registry: ToolRegistry,
        max_retries: int = 1,
    ):
        if not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("max_retries must be a non-negative integer")

        self.registry = registry
        self.max_retries = max_retries

    def execute(self, plan: ExecutionPlan) -> ExecutionReport:
        results = []
        final_output = None
        status = "completed"

        for step in plan.steps:
            tool = self.registry.get(step.tool_name)
            retry_safe = getattr(tool, "retry_safe", False) is True
            allowed_retries = self.max_retries if retry_safe else 0

            for attempt in range(allowed_retries + 1):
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
                    break

                except Exception as exc:
                    is_last_attempt = attempt >= allowed_retries

                    if is_last_attempt:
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
            if status == "failed":
                break

        return ExecutionReport(
            task_id=plan.task_id,
            goal=plan.goal,
            status=status,
            steps=tuple(results),
            final_output=final_output,
        )
