from __future__ import annotations

import ast
import math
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

MAX_EXPRESSION_LENGTH = 200
MAX_AST_NODES = 50
MAX_DEPTH = 10
MAX_ABS_RESULT = 1e12
MAX_POWER_BASE = 1e6
MAX_EXPONENT = 10


def calculate(expression: str) -> float:
    """Safely evaluate basic arithmetic with resource limits."""

    if not isinstance(expression, str):
        raise ValueError("Expression must be a string.")

    if not expression.strip():
        raise ValueError("Expression cannot be empty.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ValueError("Expression is too long.")

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("Invalid arithmetic expression.") from exc

    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise ValueError("Expression is too complex.")

    def check_result(value: Any) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Invalid numeric value.")

        try:
            result = float(value)
        except (OverflowError, ValueError) as exc:
            raise ValueError("Result is outside the permitted range.") from exc

        if not math.isfinite(result) or abs(result) > MAX_ABS_RESULT:
            raise ValueError("Result exceeds the permitted range.")

        return result

    def evaluate(node: ast.AST, depth: int = 0) -> float:
        if depth > MAX_DEPTH:
            raise ValueError("Expression nesting is too deep.")

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(
                node.value, (int, float)
            ):
                raise ValueError("Only numeric values are supported.")
            return check_result(node.value)

        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
            value = evaluate(node.operand, depth + 1)
            return check_result(_OPERATORS[type(node.op)](value))

        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)

            if isinstance(node.op, ast.Pow):
                if abs(left) > MAX_POWER_BASE or abs(right) > MAX_EXPONENT:
                    raise ValueError("Exponentiation exceeds permitted limits.")

            result = _OPERATORS[type(node.op)](left, right)
            return check_result(result)

        raise ValueError("Unsupported expression.")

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
            raise ValueError("Expression must be a string.")

        return calculate(expression)
