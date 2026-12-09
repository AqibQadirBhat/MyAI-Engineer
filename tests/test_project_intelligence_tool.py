from app.project.intelligence import analyze_project
from app.tools.project_intelligence import ProjectIntelligenceTool


def test_project_intelligence_tool_name():
    tool = ProjectIntelligenceTool()
    assert tool.name == "project_intelligence"


def test_project_intelligence_tool_schema():
    tool = ProjectIntelligenceTool()
    schema = tool.schema.to_dict()

    assert schema["name"] == "project_intelligence"
    assert schema["parameters"][0]["name"] == "root"
    assert schema["parameters"][0]["required"] is False


def test_project_intelligence_tool_execution(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')")

    tool = ProjectIntelligenceTool()
    result = tool.execute(root=str(tmp_path))

    assert result["summary"]["files_scanned"] == 1
    assert result["languages"]["Python"] == 1
    assert "main.py" in result["files"]


def test_project_intelligence_tool_default_root(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text("# Test")

    monkeypatch.chdir(tmp_path)

    tool = ProjectIntelligenceTool()
    result = tool.execute()

    assert "README.md" in result["important_files"]


def test_project_intelligence_tool_rejects_invalid_root():
    import pytest

    tool = ProjectIntelligenceTool()

    with pytest.raises(ValueError):
        tool.execute(root="")


def test_project_intelligence_tool_rejects_non_string_root():
    import pytest

    tool = ProjectIntelligenceTool()

    with pytest.raises(ValueError):
        tool.execute(root=123)
