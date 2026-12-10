import json

from app.project.technology import build_technology_profile
from app.tools.project_intelligence import ProjectIntelligenceTool


def test_detects_python_and_javascript_stack(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "fastapi>=0.100\npydantic>=2\npytest\n",
        encoding="utf-8",
    )
    (tmp_path / "package.json").write_text(
        json.dumps({
            "dependencies": {
                "react": "^18.0.0",
                "vite": "^5.0.0",
            },
            "devDependencies": {
                "tailwindcss": "^3.0.0",
            },
        }),
        encoding="utf-8",
    )
    (tmp_path / "tsconfig.json").write_text("{}")

    result = build_technology_profile(tmp_path)

    assert "requirements.txt" in result["manifests"]
    assert "package.json" in result["manifests"]
    assert "pip" in result["package_managers"]
    assert "npm" in result["package_managers"]
    assert "FastAPI" in result["frameworks"]
    assert "React" in result["frameworks"]
    assert "Vite" in result["frameworks"]
    assert "tsconfig.json" in result["configuration_files"]
    assert result["dependency_count"] == 6


def test_detects_pyproject_dependencies(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
dependencies = ["django>=4.0", "requests>=2.0"]
""",
        encoding="utf-8",
    )

    result = build_technology_profile(tmp_path)

    assert "Django" in result["frameworks"]
    assert "django" in result["dependencies"]
    assert "requests" in result["dependencies"]


def test_does_not_read_arbitrary_source_files(tmp_path):
    (tmp_path / "main.py").write_text(
        "SECRET_TOKEN = 'do-not-inspect'",
        encoding="utf-8",
    )

    result = build_technology_profile(tmp_path)

    assert result["dependencies"] == []
    assert result["manifests"] == []


def test_ignores_invalid_manifest(tmp_path):
    (tmp_path / "package.json").write_text(
        "{invalid json",
        encoding="utf-8",
    )

    result = build_technology_profile(tmp_path)

    assert "package.json" in result["manifests"]
    assert result["dependencies"] == []


def test_project_intelligence_tool_includes_technology(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "fastapi\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    result = ProjectIntelligenceTool().execute(root=str(tmp_path))

    assert "technology" in result
    assert "FastAPI" in result["technology"]["frameworks"]
    assert result["languages"]["Python"] == 1
