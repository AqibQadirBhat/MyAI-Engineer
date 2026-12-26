from __future__ import annotations

from typing import Any

from app.project.intelligence import analyze_project
from app.project.dependencies import analyze_dependency_integrity
from app.project.technology import build_technology_profile
from app.tools.base import Tool
from app.tools.schema import ToolParameter, ToolSchema


class ProjectIntelligenceTool(Tool):
    """Analyze project structure and identify its technology stack."""

    @property
    def name(self) -> str:
        return "project_intelligence"

    @property
    def description(self) -> str:
        return (
            "Analyze a project's structure, languages, frameworks, "
            "dependencies, configuration and important files. "
            "Only recognized project manifests are read."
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
                    description=(
                        "Path to the project directory. "
                        "Defaults to the current directory."
                    ),
                    required=False,
                ),
            ),
        )

    def execute(self, **kwargs: Any) -> dict:
        root = kwargs.get("root", ".")

        if not isinstance(root, str) or not root.strip():
            raise ValueError("Project root must be a non-empty string.")

        analysis = analyze_project(root)
        technology = build_technology_profile(root)

        analysis["technology"] = technology
        analysis["dependency_integrity"] = analyze_dependency_integrity(root)
        return analysis
