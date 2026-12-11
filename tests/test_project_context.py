from app.project.context import build_project_context


def test_build_project_context_combines_existing_analysis(monkeypatch):
    analysis = {
        "root": "/test/project",
        "total_files": 5,
        "total_directories": 2,
        "languages": {"Python": 4, "JSON": 1},
        "important_files": ["README.md", "pyproject.toml"],
        "structure": ["README.md", "app/", "tests/"],
    }

    technology = {
        "frameworks": ["FastAPI"],
        "dependencies": ["pytest"],
    }

    monkeypatch.setattr(
        "app.project.context.analyze_project",
        lambda root: analysis,
    )
    monkeypatch.setattr(
        "app.project.context.build_technology_profile",
        lambda root: technology,
    )

    result = build_project_context("/test/project")

    assert result["root"] == "/test/project"
    assert result["overview"]["total_files"] == 5
    assert result["overview"]["languages"]["Python"] == 4
    assert result["overview"]["important_files"] == [
        "README.md",
        "pyproject.toml",
    ]
    assert result["structure"] == analysis["structure"]
    assert result["technology"] == technology
    assert "Python (4 files)" in result["summary"]
    assert "FastAPI" in result["summary"]


def test_build_project_context_handles_empty_project(monkeypatch):
    analysis = {
        "root": "/test/empty",
        "total_files": 0,
        "total_directories": 0,
        "languages": {},
        "important_files": [],
        "structure": [],
    }

    monkeypatch.setattr(
        "app.project.context.analyze_project",
        lambda root: analysis,
    )
    monkeypatch.setattr(
        "app.project.context.build_technology_profile",
        lambda root: {},
    )

    result = build_project_context("/test/empty")

    assert result["overview"]["total_files"] == 0
    assert result["overview"]["languages"] == {}
    assert result["technology"] == {}
    assert "Not detected" in result["summary"]


def test_build_project_context_passes_root_to_both_analyzers(monkeypatch):
    received = []

    def fake_analysis(root):
        received.append(("analysis", root))
        return {
            "root": str(root),
            "total_files": 0,
            "total_directories": 0,
            "languages": {},
            "important_files": [],
            "structure": [],
        }

    def fake_technology(root):
        received.append(("technology", root))
        return {}

    monkeypatch.setattr(
        "app.project.context.analyze_project",
        fake_analysis,
    )
    monkeypatch.setattr(
        "app.project.context.build_technology_profile",
        fake_technology,
    )

    build_project_context("sample-project")

    assert received == [
        ("analysis", "sample-project"),
        ("technology", "sample-project"),
    ]
