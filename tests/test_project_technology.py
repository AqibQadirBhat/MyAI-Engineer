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


def test_dependency_integrity_detects_missing_dependencies(tmp_path):
    from app.project.dependencies import analyze_dependency_integrity

    (tmp_path / "requirements.txt").write_text(
        "pydantic\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from fastapi import FastAPI\n"
        "import pydantic\n"
        "import json\n",
        encoding="utf-8",
    )

    result = analyze_dependency_integrity(tmp_path)

    assert "fastapi" in result["potentially_missing_dependencies"]
    assert "pydantic" not in result["potentially_missing_dependencies"]
    assert "json" in result["imported_modules"]


def test_dependency_integrity_ignores_standard_library_and_local_modules(
    tmp_path,
):
    from app.project.dependencies import analyze_dependency_integrity

    (tmp_path / "requirements.txt").write_text(
        "pytest\n",
        encoding="utf-8",
    )
    (tmp_path / "helper.py").write_text(
        "VALUE = 1\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "import json\n"
        "import helper\n"
        "from pathlib import Path\n",
        encoding="utf-8",
    )

    result = analyze_dependency_integrity(tmp_path)

    assert result["potentially_missing_dependencies"] == []


def test_dependency_integrity_maps_import_names_to_packages(tmp_path):
    from app.project.dependencies import analyze_dependency_integrity

    (tmp_path / "requirements.txt").write_text(
        "Pillow\nPyYAML\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from PIL import Image\n"
        "import yaml\n",
        encoding="utf-8",
    )

    result = analyze_dependency_integrity(tmp_path)

    assert result["potentially_missing_dependencies"] == []


def test_dependency_integrity_skips_sensitive_and_ignored_files(tmp_path):
    from app.project.dependencies import analyze_dependency_integrity

    (tmp_path / "requirements.txt").write_text(
        "pytest\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "import json\n",
        encoding="utf-8",
    )

    (tmp_path / ".env").write_text(
        "SECRET=import fake_secret\n",
        encoding="utf-8",
    )

    ignored = tmp_path / ".venv"
    ignored.mkdir()
    (ignored / "fake.py").write_text(
        "import fake_venv_package\n",
        encoding="utf-8",
    )

    result = analyze_dependency_integrity(tmp_path)

    assert "fake_secret" not in result["imported_modules"]
    assert "fake_venv_package" not in result["imported_modules"]


def test_project_intelligence_tool_includes_dependency_integrity(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "pydantic\n",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "from fastapi import FastAPI\n",
        encoding="utf-8",
    )

    result = ProjectIntelligenceTool().execute(root=str(tmp_path))

    assert "dependency_integrity" in result
    assert "fastapi" in result["dependency_integrity"][
        "potentially_missing_dependencies"
    ]


def test_dependency_integrity_separates_runtime_and_test_dependencies(
    tmp_path,
):
    from app.project.dependencies import analyze_dependency_integrity

    (tmp_path / "requirements.txt").write_text(
        "pydantic\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from fastapi import FastAPI\n"
        "import pydantic\n",
        encoding="utf-8",
    )

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()

    (tests_dir / "test_main.py").write_text(
        "import pytest\n",
        encoding="utf-8",
    )

    result = analyze_dependency_integrity(tmp_path)

    assert "fastapi" in result["potentially_missing_dependencies"]
    assert "pytest" in result["potentially_missing_dev_dependencies"]
    assert "pytest" not in result["potentially_missing_dependencies"]
