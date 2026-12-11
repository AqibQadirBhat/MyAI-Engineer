from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.ai.provider import AIProvider
from app.agent.ai_planner import AIPlanner
from app.project.context import build_project_context
from app.agent.models import AgentRunResult
from app.agent.observability import ExecutionTrace
from app.agent.planner import DeterministicPlanner, PlanningError
from app.agent.executor import ToolExecutor
from app.agent.verifier import ExecutionVerifier
from app.tools.registry import ToolRegistry


class AgentEngine:
    """Coordinate AI planning, execution, verification and observability."""

    def __init__(
        self,
        registry: ToolRegistry,
        provider: AIProvider | None = None,
    ):
        self.provider = provider
        self.planner = DeterministicPlanner(registry)
        self.ai_planner = (
            AIPlanner(provider, registry)
            if provider is not None
            else None
        )
        self.executor = ToolExecutor(registry)
        self.verifier = ExecutionVerifier()

    def _record_provider_attempts(
        self,
        trace: ExecutionTrace,
        previous_count: int,
    ) -> None:
        attempts = getattr(self.provider, "attempts", [])

        for attempt in attempts[previous_count:]:
            success = getattr(attempt, "success", False)
            provider_name = getattr(attempt, "provider", "unknown")
            error = getattr(attempt, "error", None)

            trace.record(
                event_type="provider_attempt",
                component="ai_provider",
                status="success" if success else "failed",
                message=(
                    f"Provider {provider_name} completed."
                    if success
                    else f"Provider {provider_name} failed."
                ),
                metadata={
                    "provider": provider_name,
                    "error": error,
                },
            )

    def _execute_plan(
        self,
        plan,
        trace: ExecutionTrace,
        previous_attempt_count: int = 0,
    ) -> AgentRunResult:

        trace.record(
            event_type="plan_created",
            component="planner",
            status="success",
            message="Execution plan created.",
            metadata={
                "task_id": plan.task_id,
                "goal": plan.goal,
                "step_count": len(plan.steps),
            },
        )

        try:
            execution = self.executor.execute(plan)

            for step in execution.steps:
                trace.record(
                    event_type="tool_execution",
                    component=step.tool_name,
                    status="success" if step.success else "failed",
                    message=(
                        "Tool execution completed."
                        if step.success
                        else str(step.error or "Tool execution failed.")
                    ),
                    metadata={
                        "step_id": step.step_id,
                        "tool_name": step.tool_name,
                    },
                )

            verification = self.verifier.verify(plan, execution)

            trace.record(
                event_type="verification",
                component="verifier",
                status="success" if verification.valid else "failed",
                message=(
                    "Execution verification passed."
                    if verification.valid
                    else "Execution verification failed."
                ),
                metadata={
                    "issues": list(verification.issues),
                },
            )

            self._record_provider_attempts(
                trace,
                previous_attempt_count,
            )

            result = AgentRunResult(
                plan=plan,
                execution=execution,
                verification=verification,
                trace=None,
            )

            trace.finish(
                "completed" if result.success else "failed"
            )

            return AgentRunResult(
                plan=plan,
                execution=execution,
                verification=verification,
                trace=trace.to_dict(),
            )

        except Exception as exc:
            trace.record(
                event_type="agent_error",
                component="agent_engine",
                status="failed",
                message=str(exc),
                metadata={
                    "error_type": type(exc).__name__,
                },
            )

            self._record_provider_attempts(
                trace,
                previous_attempt_count,
            )

            trace.finish("failed")
            raise

    def run(
        self,
        goal: str,
        actions: Sequence[Mapping[str, Any]],
    ) -> AgentRunResult:
        """Execute an explicitly supplied, validated tool plan."""

        trace = ExecutionTrace()

        trace.record(
            event_type="agent_started",
            component="agent_engine",
            status="success",
            message="Agent execution started.",
            metadata={"mode": "explicit"},
        )

        try:
            plan = self.planner.create_plan(goal, actions)

            return self._execute_plan(plan, trace)

        except Exception as exc:
            if trace.status == "running":
                trace.record(
                    event_type="agent_error",
                    component="agent_engine",
                    status="failed",
                    message=str(exc),
                    metadata={"error_type": type(exc).__name__},
                )
                trace.finish("failed")
            raise

    def run_natural_language(self, goal: str) -> AgentRunResult:
        """Plan and execute a natural-language task using an AI provider."""

        if self.ai_planner is None:
            raise PlanningError(
                "AI provider is not configured for natural-language planning"
            )

        trace = ExecutionTrace()

        trace.record(
            event_type="agent_started",
            component="agent_engine",
            status="success",
            message="Natural-language agent execution started.",
            metadata={"mode": "natural_language"},
        )

        previous_attempt_count = len(
            getattr(self.provider, "attempts", [])
        )

        try:
            project_context = build_project_context('.')
            plan = self.ai_planner.create_plan(
                goal,
                project_context=project_context,
            )

            return self._execute_plan(
                plan,
                trace,
                previous_attempt_count,
            )

        except Exception as exc:
            if trace.status == "running":
                trace.record(
                    event_type="agent_error",
                    component="agent_engine",
                    status="failed",
                    message=str(exc),
                    metadata={"error_type": type(exc).__name__},
                )
                self._record_provider_attempts(
                    trace,
                    previous_attempt_count,
                )
                trace.finish("failed")
            raise
