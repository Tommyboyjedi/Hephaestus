"""Engineering ports and immutable request/configuration objects."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .domain import Contract, Role, Verifier
from .policy import Policy


@dataclass(frozen=True)
class Job:
    repository: Path
    revision: str
    task: str
    output: Path
    policy: Policy


class JournalPort(Protocol):
    @property
    def root(self) -> Path: ...
    def record(self, name: str, data: object) -> Path: ...
    def verification_logs(self, count: int) -> list[str]: ...
    def record_escalation(self, details: dict[str, object]) -> None: ...
    def has_escalation(self) -> bool: ...


class WorkspacePort(Protocol):
    @property
    def baseline(self) -> dict[str, str]: ...
    def apply(self, role: Role, response: dict[str, object]) -> tuple[str, ...]: ...
    def current_manifest(self) -> dict[str, str]: ...
    def freeze_tests(self) -> dict[str, str]: ...
    def assert_frozen(self, frozen: dict[str, str]) -> None: ...


class StandardsPort(Protocol):
    def check(
        self,
        roots: tuple[Path, Path],
        specification: tuple[tuple[str, ...], tuple[Contract, ...], tuple[str, ...]],
    ) -> None: ...


class RoleReportsPort(Protocol):
    def validate_report(self, role_phase: tuple[Role, str], response: dict[str, object]) -> None: ...
    def validate_advice(self, response: dict[str, object]) -> None: ...
    def test_approved(self, response: dict[str, object]) -> bool: ...
    def review_approved(self, review: dict[str, object]) -> bool: ...


class RoleAuthorityPort(Protocol):
    def escalation(self, role: Role, response: dict[str, object]) -> tuple[str, str] | None: ...
    def approved_scope(self, raw: object, policy: Policy) -> tuple[str, ...]: ...
    def validate_source_proposal(self, response: dict[str, object], scope: tuple[str, ...]) -> None: ...


@dataclass(frozen=True)
class TeamServices:
    verifier: Verifier
    reports: RoleReportsPort
    authority: RoleAuthorityPort


class TeamPort(Protocol):
    def role(
        self, assignment: tuple[Role, Path], context: tuple[JournalPort, dict[str, object]]
    ) -> dict[str, object]: ...
    def verify(self, command: tuple[str, ...], context: tuple[Path, JournalPort]) -> int: ...


class WorkflowPort(Protocol):
    def run(self, job: Job) -> str: ...


@dataclass(frozen=True)
class PreparedRepository:
    baseline: Path
    candidate: Path
    revision: str


class RepositoryPort(Protocol):
    def prepare(self, job: Job) -> PreparedRepository: ...
    def diff(self, baseline: Path, candidate: Path) -> str: ...
    def authority(self, baseline: Path, paths: tuple[str, ...]) -> dict[str, str]: ...


@dataclass(frozen=True)
class DeliveryRequest:
    job: Job
    journal: JournalPort
    workspace: WorkspacePort
    baseline: Path
    root: Path
    contracts: tuple[Contract, ...]
    frozen: dict[str, str]
    scope: tuple[str, ...]
    context: dict[str, object]


class DeliveryPort(Protocol):
    def run(self, request: DeliveryRequest) -> str: ...


@dataclass(frozen=True)
class DeliveryServices:
    standards: StandardsPort
    repository: RepositoryPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort


@dataclass(frozen=True)
class WorkflowServices:
    journal: Callable[[Path], JournalPort]
    workspace: Callable[[Path, Policy], WorkspacePort]
    repository: RepositoryPort
    delivery: DeliveryPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort
