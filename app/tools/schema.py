from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolParameter:
    """Description of one tool parameter."""

    name: str
    type: str
    description: str
    required: bool = True


@dataclass(frozen=True)
class ToolSchema:
    """Machine-readable description of a tool."""

    name: str
    description: str
    parameters: tuple[ToolParameter, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": [
                {
                    "name": parameter.name,
                    "type": parameter.type,
                    "description": parameter.description,
                    "required": parameter.required,
                }
                for parameter in self.parameters
            ],
        }
