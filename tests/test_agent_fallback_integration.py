import json

from app.ai.fallback import FallbackAIProvider
from app.ai.provider import AIProvider
from app.agent.engine import AgentEngine
from app.tools.registry import ToolRegistry
from app.tools.calculator import CalculatorTool


class FailingProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        raise RuntimeError("Primary provider unavailable")


class WorkingProvider(AIProvider):
    def generate(self, prompt: str) -> str:
        return json.dumps({
            "actions": [
                {
                    "tool_name": "calculator",
                    "arguments": {"expression": "125 * 8"}
                }
            ]
        })


def test_agent_executes_task_after_provider_fallback():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    provider = FallbackAIProvider([
        FailingProvider(),
        WorkingProvider(),
    ])

    engine = AgentEngine(registry, provider=provider)

    result = engine.run_natural_language(
        "Calculate 125 multiplied by 8"
    )

    assert result.execution.status == "completed"
    assert result.execution.final_output == 1000.0
    assert result.verification.valid is True

    assert len(provider.attempts) == 2
    assert provider.attempts[0].success is False
    assert provider.attempts[1].success is True
