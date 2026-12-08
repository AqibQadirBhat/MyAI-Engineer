from __future__ import annotations

from collections.abc import Mapping, Sequence

from app.tools.registry import ToolRegistry
from app.agent.models import AgentRunResult
from app.agent.planner import DeterministicPlanner
from app.agent.executor import ToolExecutor
from app.agent.verifier import ExecutionVerifier


class AgentEngine:
    """Coordinate planning, execution and verification."""

    def __init__(self, registry: ToolRegistry):

        self.planner = DeterministicPlanner(registry)
        self.executor = ToolExecutor(registry)
        self.verifier = ExecutionVerifier()

    def run(
        self,
        goal: str,
        actions: Sequence[Mapping],
    ) -> AgentRunResult:

        plan = self.planner.create_plan(goal, actions)
        execution = self.executor.execute(plan)
        verification = self.verifier.verify(plan, execution)

        return AgentRunResult(
            plan=plan,
            execution=execution,
            verification=verification,
        )
