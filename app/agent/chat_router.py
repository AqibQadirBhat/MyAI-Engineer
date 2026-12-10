from __future__ import annotations

from typing import Any

from app.agent.tool_orchestrator import ToolOrchestrator


def route_chat_tool(message: str, registry: Any) -> str | None:
    """Backward-compatible chat entry point for unified tool orchestration."""
    return ToolOrchestrator(registry).route(message)
