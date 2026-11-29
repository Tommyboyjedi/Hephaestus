from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from .configuration import EngineeringLimits
from .domain import EngineeringError


@dataclass(frozen=True)
class PathConfiguration:
    protected_patterns: tuple[str, ...] = (".git", ".github", ".pi", ".gitignore", "AGENTS.md", "CLAUDE.md",
                 "architecture.json", "check_architecture.py", "syntax_rules.py", "ENGINEERING_STANDARDS.md",
                 "ARCHITECTURE.md", "DEPLOYMENT.md", "ruff.toml", ".ruff.toml", "mypy.ini",
                 ".coveragerc", "tsconfig*.json", ".gitleaks.toml", "sitecustomize.py",
                 "usercustomize.py", "Pipfile*", "requirements*", "pyrightconfig.json",
                 "pyproject.toml", "requirements*.txt", "uv.lock", "poetry.lock",
                 "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                 "pytest.ini", "setup.cfg", "setup.py", "tox.ini", "conftest.py",
                 "Makefile", "Dockerfile", "Dockerfile.*", "compose*.yml",
                 "compose*.yaml", ".env*", ".gitattributes", ".gitmodules")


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
    paths: PathConfiguration = field(default_factory=PathConfiguration)
    limits: EngineeringLimits = field(default_factory=EngineeringLimits)

    @staticmethod
    def safe_path(value: str) -> PurePosixPath:
        path = PurePosixPath(value)
        if (not value or path.is_absolute() or "\\" in value or "\x00" in value
                or any(part in ("", ".", "..") for part in value.split("/"))):
            raise EngineeringError("Invalid relative path: " + repr(value))
        return path

    @staticmethod
    def matches(path: str, patterns: tuple[str, ...]) -> bool:
        return any(fnmatchcase(path, pattern) for pattern in patterns)

    def is_protected(self, name: str) -> bool:
        return (any(self.matches(part, self.paths.protected_patterns)
                    for part in self.safe_path(name).parts)
                or self.matches(name, self.immutable) or name in self.authority)

    @staticmethod
    def strings(value: object) -> tuple[str, ...]:
        if not isinstance(value, list):
            raise EngineeringError("Expected an array of nonempty strings")
        result: list[str] = []
        for item in value:
            if not isinstance(item, str) or not item:
                raise EngineeringError("Expected an array of nonempty strings")
            result.append(item)
        return tuple(result)

    @classmethod
    def load(cls, path: Path, limits: EngineeringLimits | None = None) -> Policy:
        limits = limits if limits is not None else EngineeringLimits()
        data = tomllib.loads(path.read_text())
        commands = data["verify"]
        if not isinstance(commands, list) or not commands:
            raise EngineeringError("At least one verification command is required")
        verify = tuple(cls.strings(item) for item in commands)
        red = cls.strings(data["red"])
        if not red or any(not item for item in verify):
            raise EngineeringError("Empty verification command")
        codes = data.get("red_codes", [1])
        attempts = data.get("max_attempts", limits.default_attempts)
        timeout = data.get("timeout", limits.default_timeout)
        if (not isinstance(codes, list) or not codes or any(type(c) is not int or c <= 0
                for c in codes) or type(attempts) is not int or not 1 <= attempts <= limits.max_attempts
                or type(timeout) is not int or not 1 <= timeout <= limits.max_timeout):
            raise EngineeringError("Invalid policy limits")
        source, tests = cls.strings(data["source"]), cls.strings(data["tests"])
        if not source or not tests:
            raise EngineeringError("Explicit source and test scopes are mandatory")
        authority = cls.strings(data.get("authority", []))
        for name in authority:
            cls.safe_path(name)
        return cls(source, tests, cls.strings(data.get("immutable", [])), verify, red,
                   tuple(codes), cls.strings(data.get("exceptions", [])), attempts, timeout, authority, limits=limits)
