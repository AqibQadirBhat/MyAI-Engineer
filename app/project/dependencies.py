from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path

IGNORED_DIRS = {
    ".git", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".nox", "node_modules", "site-packages",
    "dist", "build", ".next", ".turbo", ".cache",
}

SENSITIVE_SUFFIXES = {
    ".pem", ".key", ".p12", ".pfx", ".keystore", ".jks",
}

MAX_SOURCE_SIZE = 1_000_000
MAX_SOURCE_FILES = 5000

IMPORT_TO_PACKAGE = {
    "PIL": "pillow",
    "yaml": "pyyaml",
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv",
    "dateutil": "python-dateutil",
    "jwt": "pyjwt",
    "Crypto": "pycryptodome",
    "OpenSSL": "pyopenssl",
    "serial": "pyserial",
    "gi": "pygobject",
    "magic": "python-magic",
    "multipart": "python-multipart",
    "attr": "attrs",
    "tomli": "tomli",
}


def _normalise(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _is_sensitive(path: Path) -> bool:
    name = path.name.lower()

    return (
        name == ".env"
        or name.startswith(".env.")
        or path.suffix.lower() in SENSITIVE_SUFFIXES
        or any(
            word in name
            for word in ("secret", "credential", "private_key")
        )
    )


def _local_modules(root: Path) -> set[str]:
    modules = set()

    try:
        entries = list(root.iterdir())
    except OSError:
        return modules

    for entry in entries:
        if entry.is_symlink():
            continue

        if entry.is_dir() and entry.name not in IGNORED_DIRS:
            modules.add(entry.name)
        elif entry.is_file() and entry.suffix == ".py":
            modules.add(entry.stem)

    return modules


def _is_development_file(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)

    return (
        "tests" in relative.parts
        or "test" in relative.parts
        or path.name.startswith("test_")
        or path.name == "conftest.py"
    )


def analyze_dependency_integrity(
    root: str | Path,
    max_files: int = MAX_SOURCE_FILES,
) -> dict:
    """Compare Python imports with declared runtime and development packages.

    Python files are parsed but never executed. Test imports are reported
    separately from application imports.
    """

    project_root = Path(root).expanduser().resolve()

    if not project_root.is_dir():
        raise ValueError("Project root must be an existing directory.")

    if max_files < 1:
        raise ValueError("max_files must be greater than zero.")

    from app.project.technology import build_technology_profile

    technology = build_technology_profile(project_root)

    declared = {
        _normalise(name)
        for name in technology.get("dependencies", [])
    }

    local_modules = _local_modules(project_root)
    runtime_imports: set[str] = set()
    development_imports: set[str] = set()

    scanned_files = 0
    skipped_files = 0
    truncated = False
    stack = [project_root]

    while stack:
        current = stack.pop()

        try:
            with os.scandir(current) as iterator:
                entries = sorted(
                    iterator,
                    key=lambda item: item.name.lower(),
                )
        except OSError:
            skipped_files += 1
            continue

        for entry in entries:
            if entry.is_symlink():
                skipped_files += 1
                continue

            path = Path(entry.path)

            if _is_sensitive(path):
                skipped_files += 1
                continue

            try:
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in IGNORED_DIRS:
                        stack.append(path)
                    else:
                        skipped_files += 1

                elif entry.is_file(follow_symlinks=False):
                    if path.suffix != ".py":
                        continue

                    if scanned_files >= max_files:
                        truncated = True
                        break

                    if path.stat().st_size > MAX_SOURCE_SIZE:
                        skipped_files += 1
                        continue

                    try:
                        source = path.read_text(encoding="utf-8")
                        tree = ast.parse(source, filename=str(path))
                    except (OSError, UnicodeError, SyntaxError):
                        skipped_files += 1
                        continue

                    scanned_files += 1
                    target = (
                        development_imports
                        if _is_development_file(path, project_root)
                        else runtime_imports
                    )

                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                target.add(alias.name.split(".", 1)[0])

                        elif isinstance(node, ast.ImportFrom):
                            if node.level == 0 and node.module:
                                target.add(node.module.split(".", 1)[0])

            except OSError:
                skipped_files += 1

        if truncated:
            break

    def external_packages(modules: set[str]) -> set[str]:
        packages = set()

        for module in modules:
            if (
                module in sys.stdlib_module_names
                or module in local_modules
            ):
                continue

            package = IMPORT_TO_PACKAGE.get(module, module)
            packages.add(_normalise(package))

        return packages

    runtime_packages = external_packages(runtime_imports)
    development_packages = external_packages(development_imports)

    missing_runtime = sorted(runtime_packages - declared)
    missing_development = sorted(
        development_packages - declared - runtime_packages
    )

    all_imports = sorted(runtime_imports | development_imports)

    return {
        "status": (
            "incomplete"
            if missing_runtime or missing_development or truncated
            else "complete"
        ),
        "scanned_python_files": scanned_files,
        "skipped_files": skipped_files,
        "truncated": truncated,
        "imported_modules": all_imports,
        "declared_dependencies": sorted(declared),
        "potentially_missing_dependencies": missing_runtime,
        "potentially_missing_dev_dependencies": missing_development,
        "note": (
            "Static import analysis only. Dynamic imports, optional imports, "
            "platform-specific dependencies and package-name differences "
            "may require manual review."
        ),
    }
