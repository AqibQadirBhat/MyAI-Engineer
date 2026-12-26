from __future__ import annotations

from pathlib import Path
from typing import Any

from app.project.intelligence import analyze_project
from app.project.technology import build_technology_profile
from app.project.dependencies import analyze_dependency_integrity


def _build_summary(analysis: dict[str, Any], technology: dict[str, Any]) -> str:
    """Create a concise human-readable summary of a project."""

    root = analysis.get("root", "Unknown")
    total_files = analysis.get("total_files", 0)
    total_directories = analysis.get("total_directories", 0)

    languages = analysis.get("languages", {})
    language_text = (
        ", ".join(
            f"{name} ({count} files)"
            for name, count in languages.items()
        )
        if isinstance(languages, dict) and languages
        else "Not detected"
    )

    important_files = analysis.get("important_files", [])
    important_text = (
        ", ".join(str(item) for item in important_files[:15])
        if isinstance(important_files, list) and important_files
        else "None detected"
    )

    technology_text = str(technology) if technology else "Not detected"

    return (
        f"Project root: {root}\n"
        f"Files: {total_files}\n"
        f"Directories: {total_directories}\n"
        f"Languages: {language_text}\n"
        f"Important files: {important_text}\n"
        f"Technology profile: {technology_text}"
    )


def build_project_context(root: str | Path = ".") -> dict[str, Any]:
    """
    Build a unified project context using existing project intelligence
    and technology profiling.
    """

    analysis = analyze_project(root)
    technology = build_technology_profile(root)
    dependency_integrity = analyze_dependency_integrity(root)

    return {
        "root": analysis.get("root", str(Path(root).resolve())),
        "overview": {
            "total_files": analysis.get("total_files", 0),
            "total_directories": analysis.get("total_directories", 0),
            "languages": analysis.get("languages", {}),
            "important_files": analysis.get("important_files", []),
        },
        "structure": analysis.get("structure", []),
        "technology": technology,
        "dependency_integrity": dependency_integrity,
        "summary": _build_summary(analysis, technology),
    }
