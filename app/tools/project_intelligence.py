from __future__ import annotations

from typing import Any

from app.project.intelligence import analyze_project
from app.tools.base import Tool
from app.tools.schema import ToolParameter, ToolSchema


class ProjectIntelligenceTool(Tool):
    """Analyze a project's structure and technology stack."""

    @property
    def name(self) -> str:
        return "project_intelligence"

    @property
    def description(self) -> str:
        return (
            "Analyze a project directory and report its structure, "
            "programming languages, file extensions and important files. "
            "File contents are not read."
        )

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="root",
                    type="string",
                    description="Path to the project directory. Defaults to the current directory.",
                    required=False,
                ),
            ),
        )

    def execute(self, **kwargs: Any) -> dict:
        root = kwargs.get("root", ".")

        if not isinstance(root, str) or not root.strip():
            raise ValueError("Project root must be a non-empty string.")

        return analyze_project(root)
