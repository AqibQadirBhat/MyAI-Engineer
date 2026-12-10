from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any


MAX_MANIFEST_SIZE = 1_000_000
MAX_DEPENDENCIES = 100

FRAMEWORKS = {
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "streamlit": "Streamlit",
    "starlette": "Starlette",
    "pydantic": "Pydantic",
    "react": "React",
    "next": "Next.js",
    "next.js": "Next.js",
    "vue": "Vue",
    "nuxt": "Nuxt",
    "angular": "Angular",
    "@angular/core": "Angular",
    "express": "Express",
    "nestjs": "NestJS",
    "@nestjs/core": "NestJS",
    "svelte": "Svelte",
    "sveltekit": "SvelteKit",
    "tailwindcss": "Tailwind CSS",
    "vite": "Vite",
    "astro": "Astro",
    "laravel/framework": "Laravel",
    "symfony/framework-bundle": "Symfony",
    "rails": "Ruby on Rails",
}

MANIFESTS = {
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "Pipfile.lock",
    "Cargo.toml",
    "go.mod",
    "composer.json",
    "Gemfile",
}


def _safe_read(path: Path) -> str | None:
    try:
        if not path.is_file() or path.is_symlink():
            return None
        if path.stat().st_size > MAX_MANIFEST_SIZE:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _normalise(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _add_dependency(target: set[str], name: Any) -> None:
    if isinstance(name, str) and name.strip():
        target.add(name.strip())


def _python_dependencies(data: dict[str, Any], target: set[str]) -> None:
    project = data.get("project", {})
    if isinstance(project, dict):
        for item in project.get("dependencies", []):
            if isinstance(item, str):
                _add_dependency(target, re.split(r"[<>=!~;\[]", item)[0])

        optional = project.get("optional-dependencies", {})
        if isinstance(optional, dict):
            for group in optional.values():
                if isinstance(group, list):
                    for item in group:
                        if isinstance(item, str):
                            _add_dependency(
                                target,
                                re.split(r"[<>=!~;\[]", item)[0],
                            )

    poetry = data.get("tool", {}).get("poetry", {})
    if isinstance(poetry, dict):
        dependencies = poetry.get("dependencies", {})
        if isinstance(dependencies, dict):
            for name in dependencies:
                if name.lower() != "python":
                    _add_dependency(target, name)


def build_technology_profile(root: str | Path) -> dict[str, Any]:
    """Inspect allowlisted manifests without reading application source files."""
    project_root = Path(root).expanduser().resolve()

    if not project_root.is_dir():
        raise ValueError("Project root must be an existing directory.")

    dependencies: set[str] = set()
    manifests_found: list[str] = []
    package_managers: set[str] = set()
    configuration_files: list[str] = []

    for name in sorted(MANIFESTS):
        path = project_root / name
        if not path.exists():
            continue

        content = _safe_read(path)
        if content is None:
            continue

        manifests_found.append(name)

        if name == "package.json":
            package_managers.add("npm")
            try:
                data = json.loads(content)
                for section in ("dependencies", "devDependencies"):
                    values = data.get(section, {})
                    if isinstance(values, dict):
                        dependencies.update(values.keys())
            except (ValueError, AttributeError):
                pass

        elif name == "requirements.txt":
            package_managers.add("pip")
            for line in content.splitlines():
                line = line.split("#", 1)[0].strip()
                if line and not line.startswith(("-", "http:")):
                    _add_dependency(
                        dependencies,
                        re.split(r"[<>=!~;\[]", line)[0],
                    )

        elif name == "pyproject.toml":
            package_managers.add("python")
            try:
                _python_dependencies(tomllib.loads(content), dependencies)
            except (tomllib.TOMLDecodeError, AttributeError, TypeError):
                pass

        elif name in ("Pipfile", "Pipfile.lock"):
            package_managers.add("pipenv")
        elif name == "Cargo.toml":
            package_managers.add("cargo")
            try:
                data = tomllib.loads(content)
                for section in ("dependencies", "dev-dependencies"):
                    values = data.get(section, {})
                    if isinstance(values, dict):
                        dependencies.update(values.keys())
            except (tomllib.TOMLDecodeError, AttributeError):
                pass
        elif name == "go.mod":
            package_managers.add("go modules")
            for match in re.findall(
                r"(?m)^\s*([A-Za-z0-9._/-]+)\s+v[0-9]",
                content,
            ):
                _add_dependency(dependencies, match)
        elif name == "composer.json":
            package_managers.add("composer")
            try:
                data = json.loads(content)
                for section in ("require", "require-dev"):
                    values = data.get(section, {})
                    if isinstance(values, dict):
                        dependencies.update(values.keys())
            except (ValueError, AttributeError):
                pass
        elif name == "Gemfile":
            package_managers.add("bundler")

    for name in (
        "tsconfig.json",
        "vite.config.ts",
        "vite.config.js",
        "webpack.config.js",
        "docker-compose.yml",
        "docker-compose.yaml",
        "Dockerfile",
        ".github",
        "pytest.ini",
        "tox.ini",
        ".env.example",
    ):
        candidate = project_root / name
        if candidate.exists() and not candidate.is_symlink():
            configuration_files.append(name)

    frameworks = sorted({
        display
        for dependency in dependencies
        for key, display in FRAMEWORKS.items()
        if _normalise(dependency) == _normalise(key)
    })

    return {
        "manifests": manifests_found,
        "package_managers": sorted(package_managers),
        "frameworks": frameworks,
        "dependencies": sorted(dependencies)[:MAX_DEPENDENCIES],
        "dependency_count": len(dependencies),
        "configuration_files": configuration_files,
    }
