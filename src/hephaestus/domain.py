from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .reports import RoleResponse


class Role(StrEnum):
    ARCHITECT = "architect"
    TESTER = "tester"
    DEVELOPER = "developer"
    REVIEWER = "reviewer"


@dataclass(frozen=True)
class Assignment:
    role: Role
    workspace: Path
    prompt: str
    artifact: Path
    phase: str = "assignment"


@dataclass(frozen=True)
class CommandResult:
    code: int
    output: str


@dataclass(frozen=True)
class Contract:
    implementation_file: str
    implementation: str
    protocol_file: str
    protocol: str
    consumer_file: str
    consumer: str


class Agent(Protocol):
    def execute(self, assignment: Assignment) -> RoleResponse: ...


class Verifier(Protocol):
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult: ...


class EngineeringError(RuntimeError):
    """A controlled engineering failure; never an acceptance."""


@dataclass(frozen=True)
class ProcessSpec:
    argv: tuple[str, ...]
    cwd: Path
    timeout: int
    stdin: str = ""


@dataclass(frozen=True)
class ProcessOutput:
    code: int
    stdout: str
    stderr: str


class ProcessRunner(Protocol):
    def execute(self, spec: ProcessSpec) -> ProcessOutput: ...
