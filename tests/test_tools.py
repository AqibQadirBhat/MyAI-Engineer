import pytest

from app.tools.calculator import CalculatorTool
from app.tools.registry import ToolRegistry


def test_calculator_tool():
    tool = CalculatorTool()

    assert tool.name == "calculator"
    assert tool.execute(expression="10 + 5") == 15.0


def test_tool_registry():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    assert registry.list_tools() == ["calculator"]
    assert registry.execute("calculator", expression="6 * 7") == 42.0


def test_duplicate_tool_rejected():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    with pytest.raises(ValueError):
        registry.register(CalculatorTool())


def test_unknown_tool_rejected():
    registry = ToolRegistry()

    with pytest.raises(KeyError):
        registry.execute("unknown", expression="1 + 1")


def test_tool_registry_schemas():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    schemas = registry.schemas()

    assert len(schemas) == 1
    assert schemas[0]["name"] == "calculator"
    assert schemas[0]["parameters"][0]["name"] == "expression"
