from __future__ import annotations

import tomllib
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from .domain import EngineeringError

DEFAULT_ATTEMPTS = 3
DEFAULT_TIMEOUT_SECONDS = 900
MAX_TIMEOUT_SECONDS = 7200
MAX_ATTEMPTS = 10

# These files cannot be changed by either implementation role, even if globbed.
PROTECTED = (".git", ".github", ".pi", ".gitignore", "AGENTS.md", "CLAUDE.md",
             "architecture.json", "check_architecture.py", "syntax_rules.py", "ENGINEERING_STANDARDS.md",
             "ARCHITECTURE.md", "DEPLOYMENT.md", "ruff.toml", ".ruff.toml", "mypy.ini",
             ".coveragerc", "tsconfig*.json", ".gitleaks.toml", "sitecustomize.py",
             "usercustomize.py", "Pipfile*", "requirements*", "pyrightconfig.json",
             "pyproject.toml", "requirements*.txt", "uv.lock", "poetry.lock",
             "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
             "pytest.ini", "setup.cfg", "setup.py", "tox.ini", "conftest.py",
             "Makefile", "Dockerfile", "Dockerfile.*", "compose*.yml",
             "compose*.yaml", ".env*", ".gitattributes", ".gitmodules")


def safe_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (not value or path.is_absolute() or "\\" in value or "\x00" in value
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise EngineeringError("Invalid relative path: " + repr(value))
    return path


def matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatchcase(path, pattern) for pattern in patterns)


def protected(path: str) -> bool:
    return any(matches(part, PROTECTED) for part in safe_path(path).parts)


def strings(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise EngineeringError("Expected an array of nonempty strings")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise EngineeringError("Expected an array of nonempty strings")
        result.append(item)
    return tuple(result)


@dataclass(frozen=True)
class Policy:
    source: tuple[str, ...]
    tests: tuple[str, ...]
    immutable: tuple[str, ...]
    verify: tuple[tuple[str, ...], ...]
    red: tuple[str, ...]
    red_codes: tuple[int, ...]
    exceptions: tuple[str, ...]
    max_attempts: int
    timeout: int
    authority: tuple[str, ...] = ()

    @classmethod
    def load(cls, path: Path) -> Policy:
        data = tomllib.loads(path.read_text())
        commands = data["verify"]
        if not isinstance(commands, list) or not commands:
            raise EngineeringError("At least one verification command is required")
        verify = tuple(strings(item) for item in commands)
        red = strings(data["red"])
        if not red or any(not item for item in verify):
            raise EngineeringError("Empty verification command")
        codes = data.get("red_codes", [1])
        attempts = data.get("max_attempts", DEFAULT_ATTEMPTS)
        timeout = data.get("timeout", DEFAULT_TIMEOUT_SECONDS)
        if (not isinstance(codes, list) or not codes or any(type(c) is not int or c <= 0
                for c in codes) or type(attempts) is not int or not 1 <= attempts <= MAX_ATTEMPTS
                or type(timeout) is not int or not 1 <= timeout <= MAX_TIMEOUT_SECONDS):
            raise EngineeringError("Invalid policy limits")
        source, tests = strings(data["source"]), strings(data["tests"])
        if not source or not tests:
            raise EngineeringError("Explicit source and test scopes are mandatory")
        authority = strings(data.get("authority", []))
        for name in authority:
            safe_path(name)
        return cls(source, tests, strings(data.get("immutable", [])), verify, red,
                   tuple(codes), strings(data.get("exceptions", [])), attempts, timeout, authority)
