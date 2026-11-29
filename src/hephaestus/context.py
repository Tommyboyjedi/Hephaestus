"""Immutable assignment evidence and workflow handovers."""

from dataclasses import dataclass

from .inventory import AuthorityDocuments
from .reports import ArchitectPlan, Review, TestAssessment


@dataclass(frozen=True)
class Consultation:
    role: str
    question: str
    advice: str


@dataclass(frozen=True)
class Feedback:
    message: str
    verification_codes: tuple[int, ...] = ()
    test_assessment: TestAssessment | None = None
    review: Review | None = None
    logs: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvidenceContext:
    task: str
    revision: str
    source_scope: tuple[str, ...]
    test_scope: tuple[str, ...]
    immutable: tuple[str, ...]
    approved_exceptions: tuple[str, ...]
    approved_project_policy: AuthorityDocuments
    phase: str = "assignment"
    architecture: ArchitectPlan | None = None
    approved_source_paths: tuple[str, ...] = ()
    test_rationale: str = ""
    red_evidence: tuple[str, ...] = ()
    preflight: Review | None = None
    feedback: Feedback | None = None
    attempt: int = 0
    candidate_diff: str = ""
    verification_codes: tuple[int, ...] = ()
    verification_logs: tuple[str, ...] = ()
    test_assessment: TestAssessment | None = None
    developer_summary: str = ""
    requester: str = ""
    question: str = ""
    consultations: tuple[Consultation, ...] = ()


@dataclass(frozen=True)
class Blocker:
    source: str
    reason: str
    review: Review | None = None
    feedback: Feedback | None = None
