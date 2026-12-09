from app.project.intelligence import analyze_project


def test_analyzes_project_structure(tmp_path):
    (tmp_path / "app").mkdir()

    (tmp_path / "app" / "main.py").write_text(
        "print('hello')"
    )

    (tmp_path / "README.md").write_text("# Project")
    (tmp_path / "requirements.txt").write_text("pytest")

    result = analyze_project(tmp_path)

    assert result["summary"]["files_scanned"] == 3
    assert result["languages"]["Python"] == 1
    assert "README.md" in result["important_files"]
    assert "requirements.txt" in result["important_files"]
    assert "app" in result["directories"]


def test_ignores_cache_and_virtual_environment(tmp_path):
    for folder in (".venv", "__pycache__", ".git"):
        directory = tmp_path / folder
        directory.mkdir()
        (directory / "hidden.py").write_text("ignored")

    (tmp_path / "main.py").write_text("visible")

    result = analyze_project(tmp_path)

    assert result["files"] == ["main.py"]
    assert result["summary"]["files_scanned"] == 1


def test_skips_sensitive_files(tmp_path):
    (tmp_path / "main.py").write_text("code")
    (tmp_path / ".env").write_text("SECRET=value")
    (tmp_path / "credentials.json").write_text("{}")
    (tmp_path / "private.pem").write_text("private")

    result = analyze_project(tmp_path)

    assert result["files"] == ["main.py"]


def test_rejects_invalid_root(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        analyze_project(tmp_path / "missing")


def test_rejects_invalid_limits(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        analyze_project(tmp_path, max_files=0)


def test_respects_file_limit(tmp_path):
    for name in ("a.py", "b.py", "c.py"):
        (tmp_path / name).write_text("code")

    result = analyze_project(tmp_path, max_files=2)

    assert result["summary"]["files_scanned"] == 2
    assert result["summary"]["truncated"] is True
