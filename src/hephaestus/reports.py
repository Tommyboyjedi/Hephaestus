"""Typed role messages. No raw JSON object crosses an application service boundary."""

from dataclasses import dataclass
from typing import Protocol

from .domain import Contract


@dataclass(frozen=True)
class FileChange:
    path: str
    content: str


@dataclass(frozen=True)
class FileProposal:
    description: str
    files: tuple[FileChange, ...]
    kind: str


@dataclass(frozen=True)
class ArchitectPlan:
    design: str
    contracts: tuple[Contract, ...]
    source_paths: tuple[str, ...]
    invariants: tuple[str, ...]
    acceptance: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceItem:
    criterion: str
    detail: str


@dataclass(frozen=True)
class SolidAssessment:
    single_responsibility: bool
    open_closed: bool
    liskov: bool
    interface_segregation: bool
    dependency_inversion: bool

    @property
    def passed(self) -> bool:
        return all((self.single_responsibility, self.open_closed, self.liskov,
                    self.interface_segregation, self.dependency_inversion))


@dataclass(frozen=True)
class Review:
    verdict: str
    findings: tuple[str, ...]
    solid: SolidAssessment
    polymorphism: bool
    test_adequacy: bool
    engineering_compliant: bool
    evidence: tuple[EvidenceItem, ...]


@dataclass(frozen=True)
class TestAssessment:
    verdict: str
    findings: tuple[str, ...]
    evidence: str


@dataclass(frozen=True)
class Advice:
    advice: str
    requires_operator: bool


@dataclass(frozen=True)
class Escalation:
    target: str
    reason: str
    legacy: bool = False


type RoleResponse = ArchitectPlan | FileProposal | Review | TestAssessment | Advice | Escalation


@dataclass(frozen=True)
class ReviewCriteria:
    engineering_rules: tuple[str, ...] = tuple(f"ENG-{number:03d}" for number in range(1, 17))

    @property
    def names(self) -> frozenset[str]:
        return frozenset((*"SOLID", "polymorphism", "tests", *self.engineering_rules))


class ReportCodecPort(Protocol):
    def decode(self, text: str) -> RoleResponse: ...
    def encode(self, response: RoleResponse) -> str: ...
