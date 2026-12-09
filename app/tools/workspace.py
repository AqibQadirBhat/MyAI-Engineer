from __future__ import annotations

import shlex
import subprocess
from pathlib import Path
from typing import Any

from app.tools.base import Tool
from app.tools.schema import ToolParameter, ToolSchema


MAX_READ_BYTES = 1_000_000
MAX_WRITE_BYTES = 1_000_000
MAX_COMMAND_OUTPUT = 20_000

BLOCKED_PARTS = {
    ".git",
    ".ssh",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
}

BLOCKED_NAMES = {
    ".env",
    "id_rsa",
    "id_ed25519",
    "credentials",
    "secrets.json",
}


class WorkspaceTool(Tool):
    """Base class for tools restricted to one project workspace."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root or Path.cwd()).resolve()

    def _resolve(self, value: str) -> Path:
        candidate = Path(value)

        if candidate.is_absolute():
            raise ValueError("Absolute paths are not allowed.")

        if any(
            part in BLOCKED_PARTS
            or part in BLOCKED_NAMES
            or part.startswith(".env")
            for part in candidate.parts
        ):
            raise ValueError("Access to this path is blocked.")

        target = (self.root / candidate).resolve()

        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise ValueError(
                "Path escapes the project workspace."
            ) from exc

        return target


class ListFilesTool(WorkspaceTool):
    @property
    def name(self) -> str:
        return "list_files"

    @property
    def description(self) -> str:
        return "List files and directories inside the project workspace."

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="path",
                    type="string",
                    description="Workspace-relative directory. Defaults to root.",
                    required=False,
                ),
            ),
        )

    def execute(self, path: str = ".") -> dict[str, Any]:
        directory = self._resolve(path)

        if not directory.is_dir():
            raise ValueError("Directory does not exist.")

        entries = []

        for item in sorted(
            directory.iterdir(),
            key=lambda p: p.name.lower(),
        ):
            if (
                item.name in BLOCKED_PARTS
                or item.name in BLOCKED_NAMES
                or item.name.startswith(".env")
            ):
                continue

            try:
                item.resolve().relative_to(self.root)
            except ValueError:
                continue

            entries.append({
                "name": item.name,
                "type": "directory" if item.is_dir() else "file",
            })

        return {"path": path, "entries": entries}


class ReadFileTool(WorkspaceTool):
    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return "Read a UTF-8 text file inside the project workspace."

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="path",
                    type="string",
                    description="Workspace-relative file path.",
                ),
            ),
        )

    def execute(self, path: str) -> dict[str, Any]:
        target = self._resolve(path)

        if not target.is_file():
            raise ValueError("File does not exist.")

        if target.stat().st_size > MAX_READ_BYTES:
            raise ValueError("File exceeds the 1 MB read limit.")

        try:
            content = target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "Only UTF-8 text files can be read."
            ) from exc

        return {"path": path, "content": content}


class WriteFileTool(WorkspaceTool):
    @property
    def name(self) -> str:
        return "write_file"

    @property
    def description(self) -> str:
        return "Create or overwrite a UTF-8 text file inside the workspace."

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="path",
                    type="string",
                    description="Workspace-relative destination file path.",
                ),
                ToolParameter(
                    name="content",
                    type="string",
                    description="Complete UTF-8 text content to write.",
                ),
            ),
        )

    def execute(self, path: str, content: str) -> dict[str, Any]:
        target = self._resolve(path)

        if not isinstance(content, str):
            raise ValueError("Content must be text.")

        if len(content.encode("utf-8")) > MAX_WRITE_BYTES:
            raise ValueError("Content exceeds the 1 MB write limit.")

        if target.exists() and not target.is_file():
            raise ValueError("Destination is not a regular file.")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        return {
            "path": path,
            "status": "written",
            "bytes_written": target.stat().st_size,
        }


class RunCommandTool(WorkspaceTool):
    """Run a restricted set of development commands without a shell."""

    @property
    def name(self) -> str:
        return "run_command"

    @property
    def description(self) -> str:
        return "Run approved test, build and read-only Git commands."

    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=(
                ToolParameter(
                    name="command",
                    type="string",
                    description="Approved command, such as pytest -q.",
                ),
            ),
        )

    @staticmethod
    def _pytest_args_allowed(args: list[str]) -> bool:
        allowed_flags = {
            "-q",
            "-v",
            "--version",
            "--collect-only",
        }
        return all(arg in allowed_flags for arg in args)

    @classmethod
    def _is_allowed(cls, args: list[str]) -> bool:
        if not args:
            return False

        if args[0] == "pytest":
            return cls._pytest_args_allowed(args[1:])

        if args[0] == "python":
            return (
                len(args) >= 3
                and args[1:3] == ["-m", "pytest"]
                and cls._pytest_args_allowed(args[3:])
            )

        if args[0] == "git":
            return len(args) == 2 and args[1] in {
                "status",
                "diff",
                "log",
            }

        if args[0] == "npm":
            return args[1:] in (
                ["test"],
                ["run", "build"],
            )

        return False

    def execute(self, command: str) -> dict[str, Any]:
        if not isinstance(command, str) or not command.strip():
            raise ValueError("A command is required.")

        if len(command) > 1000:
            raise ValueError("Command exceeds the length limit.")

        try:
            args = shlex.split(command)
        except ValueError as exc:
            raise ValueError("Invalid command syntax.") from exc

        if not self._is_allowed(args):
            raise ValueError(
                "Command is not in the approved command allowlist."
            )

        result = subprocess.run(
            args,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
            shell=False,
        )

        return {
            "command": command,
            "returncode": result.returncode,
            "success": result.returncode == 0,
            "stdout": result.stdout[-MAX_COMMAND_OUTPUT:],
            "stderr": result.stderr[-MAX_COMMAND_OUTPUT:],
        }
