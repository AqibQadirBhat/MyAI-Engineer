from __future__ import annotations

import json

from app.ai.provider import AIProvider
from app.agent.models import ExecutionPlan
from app.agent.planner import DeterministicPlanner, PlanningError
from app.tools.registry import ToolRegistry


class AIPlanner:
    """Convert natural-language goals into validated execution plans."""

    def __init__(
        self,
        provider: AIProvider,
        registry: ToolRegistry,
    ) -> None:
        self.provider = provider
        self.registry = registry
        self.validator = DeterministicPlanner(registry)

    def create_plan(
        self,
        goal: str,
        project_context: dict | None = None,
    ) -> ExecutionPlan:
        if not isinstance(goal, str) or not goal.strip():
            raise PlanningError("Task goal cannot be empty")

        schemas = self.registry.schemas()

        context_text = (
            json.dumps(project_context, indent=2, default=str)
            if project_context
            else "No project context provided."
        )

        prompt = f"""
You are the planning component of MyAIEngineer.

Convert the user's goal into a sequence of tool actions.

PROJECT CONTEXT:
{context_text}

Use this context to understand the existing codebase.
Prefer the project's detected languages, frameworks and dependencies.
Respect its existing structure and important files.
Do not assume files, frameworks or dependencies that are not shown.

USER GOAL:
{goal}

AVAILABLE TOOLS:
{json.dumps(schemas, indent=2)}

RULES:
- Use only the tools listed above.
- Use only their declared parameters.
- Supply all required arguments.
- Do not invent tools.
- Do not execute anything.
- Return valid JSON only.
- Do not include Markdown or explanations.

Required JSON structure:
{{
  "actions": [
    {{
      "tool_name": "registered_tool_name",
      "arguments": {{}}
    }}
  ]
}}
"""

        response = self.provider.generate(prompt)

        try:
            payload = json.loads(response)
        except (TypeError, json.JSONDecodeError) as exc:
            raise PlanningError(
                "AI planner returned invalid JSON"
            ) from exc

        if not isinstance(payload, dict):
            raise PlanningError("AI plan must be a JSON object")

        if set(payload) != {"actions"}:
            raise PlanningError("AI plan contains unsupported fields")

        actions = payload["actions"]

        if not isinstance(actions, list):
            raise PlanningError("AI plan actions must be a list")

        return self.validator.create_plan(goal, actions)
