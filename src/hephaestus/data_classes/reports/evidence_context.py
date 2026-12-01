from dataclasses import dataclass

from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_completion import BehaviourCompletion
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_step import BehaviourStep
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.behaviour_tree import BehaviourTree
from hephaestus.data_classes.reports.consultation import Consultation
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.oracle_facts import OracleFacts
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.request_span import RequestSpan
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_dispute import TestDispute
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence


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
    compliance_findings: tuple[str, ...] = ()
    failures: tuple[Feedback, ...] = ()
    recovery_diagnosis: RecoveryDiagnosis | None = None
    behaviour_step: BehaviourStep | None = None
    completed_steps: tuple[str, ...] = ()
    report_correction: str = ""
    mechanical_intake_passed: bool = False
    commissioned_source_paths: tuple[str, ...] = ()
    specification: BehaviourSpecification | None = None
    test_trace: tuple[BehaviourTrace, ...] = ()
    developer_trace: tuple[BehaviourTrace, ...] = ()
    request_index: tuple[RequestSpan, ...] = ()
    rejected_tests: FileProposal | None = None
    red_gate: RedGateEvidence | None = None
    rejected_report: RoleResponse | None = None
    missing_trace_ids: tuple[str, ...] = ()
    behaviour_tree: BehaviourTree | None = None
    active_behaviour: Behaviour | None = None
    subdivision_failure: RoleFailure | None = None
    prior_rejections: int = 0
    parent_closure: bool = False
    completed_behaviours: tuple[BehaviourCompletion, ...] = ()
    test_selectors: tuple[str, ...] = ()
    already_satisfied: bool = False
    green_assessment: RedAssessment | None = None
    test_lint_evidence: tuple[str, ...] = ()
    refactor_target: str = ""
    provisional_tests: FileProposal | None = None
    oracle_assessment: TestAssessment | None = None
    test_dispute: TestDispute | None = None
    disputed_selectors: tuple[str, ...] = ()
    oracle_facts: OracleFacts | None = None
