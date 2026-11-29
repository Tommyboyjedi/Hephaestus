"""Typed service contracts and composition requests."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .adapters import PiConfig
from .configuration import EngineeringLimits
from .context import Blocker, EvidenceContext
from .domain import Contract, Role, Verifier
from .inventory import AuthorityDocuments, InventoryPort, Manifest
from .policy import Policy
from .prompts import PromptPort
from .reports import Advice, ArchitectPlan, Escalation, FileProposal, ReportCodecPort, RoleResponse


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
    def record(self, name: str, serialized: str) -> Path: ...
    def verification_logs(self, count: int) -> tuple[str, ...]: ...
    def record_escalation(self, details: Blocker) -> None: ...
    def has_escalation(self) -> bool: ...


class WorkspacePort(Protocol):
    @property
    def baseline(self) -> Manifest: ...
    def apply(self, role: Role, response: FileProposal) -> tuple[str, ...]: ...
    def current_manifest(self) -> Manifest: ...
    def freeze_tests(self) -> Manifest: ...
    def assert_frozen(self, frozen: Manifest) -> None: ...


@dataclass(frozen=True)
class StandardsRequest:
    baseline: Path
    candidate: Path
    changed: tuple[str, ...]
    contracts: tuple[Contract, ...]
    exceptions: tuple[str, ...]


class StandardsPort(Protocol):
    def check(self, request: StandardsRequest) -> None: ...
    def check_tests(self, request: StandardsRequest) -> None: ...


class RoleReportsPort(Protocol):
    def validate_report(self, role_phase: tuple[Role, str], response: RoleResponse) -> None: ...
    def validate_advice(self, response: RoleResponse) -> Advice: ...
    def test_approved(self, response: RoleResponse) -> bool: ...
    def review_approved(self, review: RoleResponse) -> bool: ...


class RoleAuthorityPort(Protocol):
    def escalation(self, role: Role, response: RoleResponse) -> Escalation | None: ...
    def approved_scope(self, plan: ArchitectPlan, policy: Policy) -> tuple[str, ...]: ...
    def validate_source_proposal(self, response: RoleResponse, scope: tuple[str, ...]) -> None: ...


@dataclass(frozen=True)
class TeamServices:
    verifier: Verifier
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    inventory: InventoryPort
    prompts: PromptPort
    codec: ReportCodecPort
    limits: EngineeringLimits


@dataclass(frozen=True)
class RoleRequest:
    role: Role
    root: Path
    journal: JournalPort
    evidence: EvidenceContext


@dataclass(frozen=True)
class VerificationRequest:
    root: Path
    journal: JournalPort
    command: tuple[str, ...]


class TeamPort(Protocol):
    def role(self, request: RoleRequest) -> RoleResponse: ...
    def verify(self, request: VerificationRequest) -> int: ...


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
    def authority(self, baseline: Path, paths: tuple[str, ...]) -> AuthorityDocuments: ...


@dataclass(frozen=True)
class DeliveryRequest:
    job: Job
    journal: JournalPort
    workspace: WorkspacePort
    baseline: Path
    root: Path
    contracts: tuple[Contract, ...]
    frozen: Manifest
    scope: tuple[str, ...]
    context: EvidenceContext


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
    standards: StandardsPort


class WorkflowFactoryPort(Protocol):
    def compose(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort: ...


class CliPort(Protocol):
    def run(self) -> int: ...
