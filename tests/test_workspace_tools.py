import pytest

from app.tools.workspace import (
    ListFilesTool,
    ReadFileTool,
    WriteFileTool,
    RunCommandTool,
)


def test_list_files_excludes_sensitive_entries(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=value", encoding="utf-8")
    (tmp_path / ".git").mkdir()

    result = ListFilesTool(tmp_path).execute()

    names = {entry["name"] for entry in result["entries"]}
    assert "main.py" in names
    assert ".env" not in names
    assert ".git" not in names


def test_read_file_reads_workspace_file(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    result = ReadFileTool(tmp_path).execute("main.py")

    assert result["content"] == "print('hello')"


@pytest.mark.parametrize(
    "path",
    ["../outside.txt", "/etc/passwd", ".env", ".ssh/id_rsa", ".git/config"],
)
def test_read_file_blocks_unsafe_paths(tmp_path, path):
    with pytest.raises(ValueError):
        ReadFileTool(tmp_path).execute(path)


def test_write_file_creates_nested_file(tmp_path):
    result = WriteFileTool(tmp_path).execute(
        "src/example.py",
        "print('created')",
    )

    assert result["status"] == "written"
    assert (tmp_path / "src/example.py").read_text(encoding="utf-8") == (
        "print('created')"
    )


def test_write_file_blocks_sensitive_paths(tmp_path):
    with pytest.raises(ValueError):
        WriteFileTool(tmp_path).execute(".env", "SECRET=value")


def test_run_command_executes_pytest(tmp_path):
    result = RunCommandTool(tmp_path).execute("pytest --version")

    assert result["success"] is True
    assert "pytest" in result["stdout"].lower()


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf .",
        "python -c print(1)",
        "pip install something",
        "pytest -q; rm -rf .",
        "git push origin main",
    ],
)
def test_run_command_rejects_unapproved_commands(tmp_path, command):
    with pytest.raises(ValueError):
        RunCommandTool(tmp_path).execute(command)
