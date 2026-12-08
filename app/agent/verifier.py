from __future__ import annotations

from app.agent.models import (
    ExecutionPlan,
    ExecutionReport,
    VerificationReport,
)


class ExecutionVerifier:
    """Check that execution results accurately represent the plan."""

    def verify(
        self,
        plan: ExecutionPlan,
        execution: ExecutionReport,
    ) -> VerificationReport:

        issues = []

        if execution.task_id != plan.task_id:
            issues.append("Task ID does not match the execution plan")

        if execution.goal != plan.goal:
            issues.append("Task goal does not match the execution plan")

        if not execution.steps:
            issues.append("No execution steps were recorded")

        if len(execution.steps) > len(plan.steps):
            issues.append("Execution contains unexpected steps")

        for index, result in enumerate(execution.steps):

            if index >= len(plan.steps):
                break

            expected = plan.steps[index]

            if result.step_id != expected.step_id:
                issues.append(f"Unexpected step ID at position {index + 1}")

            if result.tool_name != expected.tool_name:
                issues.append(f"Unexpected tool at position {index + 1}")

            if not result.success and index != len(execution.steps) - 1:
                issues.append("Execution continued after a failed step")

        failed_steps = [
            step for step in execution.steps if not step.success
        ]

        if failed_steps and execution.status != "failed":
            issues.append("Execution status does not report the failure")

        if not failed_steps:
            if execution.status != "completed":
                issues.append("Execution status is inconsistent")

            if len(execution.steps) != len(plan.steps):
                issues.append("Execution did not complete all planned steps")

        if execution.status not in {"completed", "failed"}:
            issues.append("Unknown execution status")

        return VerificationReport(
            valid=not issues,
            issues=tuple(issues),
        )
