from __future__ import annotations

import json
import re
from typing import Any


CALCULATION = re.compile(
    r"^\s*(?:(?:please\s+)?(?:calculate|compute|what\s+is|how\s+much\s+is)\s+)?"
    r"(-?\d+(?:\.\d+)?)\s*"
    r"(multiplied\s+by|divided\s+by|plus|minus|times|over|[+*/x-])"
    r"\s*(-?\d+(?:\.\d+)?)\s*[?.!]*\s*$",
    re.IGNORECASE,
)


class ToolOrchestrator:
    """Central intent selection and execution layer for registered tools."""

    def __init__(self, registry: Any) -> None:
        self.registry = registry

    @staticmethod
    def _display_result(value: Any) -> str:
        if isinstance(value, str):
            return value

        if hasattr(value, "model_dump"):
            value = value.model_dump()
        elif hasattr(value, "__dict__") and not isinstance(value, dict):
            value = vars(value)

        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, indent=2, ensure_ascii=False, default=str)

        return str(value)

    def _execute(self, name: str, **arguments: Any) -> str:
        try:
            result = self.registry.execute(name, **arguments)
            return self._display_result(result)
        except Exception as exc:
            return (
                f"The {name} tool could not complete the request: "
                f"{type(exc).__name__}: {exc}"
            )

    def route(self, message: str) -> str | None:
        """Select and execute a suitable tool, or return None for normal chat."""
        text = message.strip()
        if not text:
            return None

        calculation = CALCULATION.fullmatch(text)
        if calculation:
            left, operation, right = calculation.groups()
            symbol = {
                "multiplied by": "*",
                "times": "*",
                "x": "*",
                "divided by": "/",
                "over": "/",
                "plus": "+",
                "minus": "-",
            }.get(operation.lower(), operation)

            expression = f"{left} {symbol} {right}"
            return f"{expression} = {self._execute('calculator', expression=expression)}"

        # File operations must be checked before project analysis.
        read_match = re.search(
            r"\b(?:read|open|show)\s+(?:the\s+)?(?:file\s+)?"
            r'["\']?([A-Za-z0-9_./-]+\.[A-Za-z0-9_-]+)["\']?',
            text,
            re.IGNORECASE,
        )

        if read_match and not re.search(
            r"\b(files|file list|directory listing)\b",
            text,
            re.IGNORECASE,
        ):
            return self._execute("read_file", path=read_match.group(1))

        if re.search(
            r"\b(list|show)\s+(?:all\s+)?(?:the\s+)?"
            r"(?:project\s+)?files\b|\b(list|show)\s+directory\b",
            text,
            re.IGNORECASE,
        ):
            path_match = re.search(
                r'\b(?:in|inside|under)\s+["\']?([A-Za-z0-9_./-]+)',
                text,
                re.IGNORECASE,
            )
            path = path_match.group(1) if path_match else "."
            return self._execute("list_files", path=path)

        # Only explicit analysis or overview requests reach project intelligence.
        if re.search(
            r"\b(analy[sz]e|inspect|summari[sz]e|understand)\b.*"
            r"|\b(project|codebase|workspace)\s+"
            r"(overview|structure|analysis)\b"
            r"|\b(analy[sz]e|inspect)\s+"
            r"(this\s+)?(project|codebase|workspace)\b",
            text,
            re.IGNORECASE,
        ):
            return self._execute("project_intelligence")

        return None
