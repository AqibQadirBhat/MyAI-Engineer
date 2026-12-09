from __future__ import annotations

import os
from collections import Counter
from pathlib import Path


IGNORED_DIRS = {
    ".git", ".venv", "venv", "env",
    "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache",
    ".tox", ".nox", "node_modules",
    "site-packages", "dist", "build",
    ".next", ".turbo", ".cache",
}

SENSITIVE_SUFFIXES = {
    ".pem", ".key", ".p12", ".pfx",
    ".keystore", ".jks",
}

SENSITIVE_NAMES = {
    ".env", ".env.local", ".env.production",
    "id_rsa", "id_ed25519",
    "credentials.json", "secrets.json",
}

IMPORTANT_FILES = {
    "readme.md", "license", ".gitignore",
    "pyproject.toml", "requirements.txt",
    "requirements-dev.txt", "setup.py",
    "setup.cfg", "pytest.ini", "tox.ini",
    "pipfile", "pipfile.lock", "poetry.lock",
    "uv.lock", "package.json",
    "package-lock.json", "pnpm-lock.yaml",
    "yarn.lock", "tsconfig.json",
    "cargo.toml", "go.mod", "gemfile",
    "composer.json", "dockerfile",
    "docker-compose.yml", "makefile",
}

LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".c": "C",
    ".cpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
    ".sh": "Shell",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".json": "JSON",
    ".md": "Markdown",
}


def _is_sensitive(name: str) -> bool:
    lower = name.lower()

    return (
        lower in SENSITIVE_NAMES
        or lower.startswith(".env.")
        or Path(lower).suffix in SENSITIVE_SUFFIXES
        or any(
            word in lower
            for word in ("secret", "credential", "private_key")
        )
    )


def analyze_project(
    root: str | Path,
    max_files: int = 5000,
    max_depth: int = 8,
) -> dict:
    """Safely analyze project structure without reading file contents."""

    root = Path(root).expanduser().resolve()

    if not root.is_dir():
        raise ValueError("Project root must be an existing directory.")

    if max_files < 1 or max_depth < 0:
        raise ValueError("Invalid project scan limits.")

    directories = []
    files = []
    important_files = []

    extensions = Counter()
    languages = Counter()

    skipped = 0
    truncated = False

    stack = [(root, 0)]

    while stack:
        current, depth = stack.pop()

        try:
            with os.scandir(current) as iterator:
                entries = sorted(
                    iterator,
                    key=lambda entry: entry.name.lower(),
                    reverse=True,
                )
        except OSError:
            skipped += 1
            continue

        for entry in entries:
            if entry.is_symlink():
                skipped += 1
                continue

            if _is_sensitive(entry.name):
                skipped += 1
                continue

            path = Path(entry.path)
            relative = path.relative_to(root).as_posix()

            try:
                if entry.is_dir(follow_symlinks=False):
                    if entry.name in IGNORED_DIRS:
                        skipped += 1
                        continue

                    directories.append(relative)

                    if depth < max_depth:
                        stack.append((path, depth + 1))
                    else:
                        skipped += 1

                elif entry.is_file(follow_symlinks=False):
                    if len(files) >= max_files:
                        truncated = True
                        break

                    files.append(relative)

                    suffix = path.suffix.lower()

                    if suffix:
                        extensions[suffix] += 1

                    language = LANGUAGES.get(suffix)

                    if language:
                        languages[language] += 1

                    if entry.name.lower() in IMPORTANT_FILES:
                        important_files.append(relative)

            except OSError:
                skipped += 1

        if truncated:
            break

    return {
        "root": str(root),
        "summary": {
            "directories_scanned": len(directories),
            "files_scanned": len(files),
            "items_skipped": skipped,
            "truncated": truncated,
        },
        "languages": dict(sorted(languages.items())),
        "extensions": dict(sorted(extensions.items())),
        "important_files": sorted(important_files),
        "directories": sorted(directories),
        "files": sorted(files),
    }
