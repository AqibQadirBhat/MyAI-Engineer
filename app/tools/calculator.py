from __future__ import annotations

import ast
import operator
from typing import Any

from app.tools.base import Tool
from app.tools.schema import ToolParameter, ToolSchema


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression: str) -> float:
    """Safely evaluate basic arithmetic expressions."""

    tree = ast.parse(expression, mode="eval")

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)

        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](evaluate(node.operand))

        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](
                evaluate(node.left),
                evaluate(node.right),
            )

        raise ValueError("Unsupported expression")

    return evaluate(tree.body)


class CalculatorTool(Tool):
    """Tool wrapper around the safe calculator."""

    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return "Perform basic arithmetic safely."

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="expression",
                    type="string",
                    description="Arithmetic expression to calculate.",
                ),
            ),
        )

    def execute(self, **kwargs: Any) -> float:
        expression = kwargs.get("expression")

        if not isinstance(expression, str):
            raise ValueError("expression must be a string")

        return calculate(expression)
