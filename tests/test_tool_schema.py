from app.tools.calculator import CalculatorTool


def test_calculator_schema():
    tool = CalculatorTool()
    schema = tool.schema

    assert schema.name == "calculator"
    assert schema.description == "Perform basic arithmetic safely."

    assert len(schema.parameters) == 1

    parameter = schema.parameters[0]

    assert parameter.name == "expression"
    assert parameter.type == "string"
    assert parameter.required is True


def test_schema_to_dict():
    tool = CalculatorTool()
    schema = tool.schema.to_dict()

    assert schema == {
        "name": "calculator",
        "description": "Perform basic arithmetic safely.",
        "parameters": [
            {
                "name": "expression",
                "type": "string",
                "description": "Arithmetic expression to calculate.",
                "required": True,
            }
        ],
    }
