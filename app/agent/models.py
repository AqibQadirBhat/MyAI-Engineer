from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    tool_name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ExecutionPlan:
    task_id: str
    goal: str
    steps: tuple[PlanStep, ...]


@dataclass(frozen=True)
class StepResult:
    step_id: str
    tool_name: str
    success: bool
    output: Any = None
    error: str | None = None


@dataclass(frozen=True)
class ExecutionReport:
    task_id: str
    goal: str
    status: str
    steps: tuple[StepResult, ...]
    final_output: Any = None


@dataclass(frozen=True)
class VerificationReport:
    valid: bool
    issues: tuple[str, ...]


@dataclass(frozen=True)
class AgentRunResult:
    plan: ExecutionPlan
    execution: ExecutionReport
    verification: VerificationReport
    trace: dict[str, Any] | None = None

    @property
    def success(self) -> bool:
        return (
            self.execution.status == "completed"
            and self.verification.valid
        )
