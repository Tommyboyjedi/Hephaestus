from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.registry_reader import RegistryReader
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.evidence_item import EvidenceItem
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.solid_assessment import SolidAssessment
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from hephaestus.services.journal import Journal
from hephaestus.services.review_audit_facts import ReviewAuditFacts
from hephaestus.services.review_facts import ReviewFacts


class TestReviewFacts:
    @pytest.fixture
    def request_record(self, tmp_path: Path) -> RoleRequest:
        root = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        evidence = EvidenceContext("Inspect baseline", "fixture", (), (), (), (),
                                  AuthorityDocuments(), mechanical_intake_passed=True)
        policy = Policy(("src/*",), ("tests/*",), (), (("true",),), ("false",), (1,), (), 2, 10)
        return RoleRequest(Role.REVIEWER, root, Journal(tmp_path, EngineeringLimits()), evidence,
                           policy, Composition().workspace_factory(root, policy))

    def test_registered_command_binding_disproves_missing_claim(self, request_record: RoleRequest) -> None:
        claim = ReviewClaim("Missing command binding", "ENG-003", ClaimKind.MISSING_BINDING,
                            "entrypoints.demo_command.DemoCommand", "architecture.json",
                            "0")
        result = ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(claim))
        assert result is not None and result[0] == FailureKind.FACT
        assert "binding exists" in result[1]
        assert ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(
            replace(claim, subject="services.absent.Missing"))) == (
                FailureKind.AUDIT_DISPUTE, "Claim conflicts with established intake audit: services.absent.Missing")

    @pytest.mark.parametrize(("path", "locator"), [
        ("architecture.json", "fabricated excerpt"),
        ("architecture.json", "1"),
        ("architecture.json", "400000"),
        ("../outside.py", "0"),
        ("src/demo/nonexistent.py", "0"),
        ("@assignment", "fabricated evidence"),
        ("@assignment", "architecture"),
        ("@red", "0"),
        ("@verification", "0"),
    ])
    def test_invalid_provenance(self, request_record: RoleRequest, path: str, locator: str) -> None:
        claim = ReviewClaim("defect", "ENG-003", ClaimKind.SEMANTIC, "subject", path, locator)
        result = ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(claim))
        assert result is not None and result[0] == FailureKind.FACT

    @pytest.mark.parametrize(("path", "locator"), [
        ("@assignment", "task"), ("@red", "0"), ("@verification", "0"), ("architecture.json", "0"),
    ])
    def test_resolved_evidence_addresses(self, request_record: RoleRequest, path: str, locator: str) -> None:
        request_record = replace(request_record, evidence=replace(request_record.evidence,
            red_evidence=('{"code":1,"output":"ImportError"}',),
            verification_logs=('{"code":0,"output":"passed"}',)))
        claim = ReviewClaim("defect", "ENG-003", ClaimKind.SEMANTIC, "subject", path, locator)
        assert ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(claim)) is None
        assert list(request_record.journal.root.glob("*-review-citation.json"))

    def test_pending_implementation_is_not_a_preflight_defect(self, request_record: RoleRequest) -> None:
        target = "src/demo/services/lower_formatter.py"
        request_record = replace(request_record, evidence=replace(request_record.evidence,
            phase="preflight", approved_source_paths=(target,)))
        claim = ReviewClaim("missing implementation", "ENG-003", ClaimKind.MISSING_FILE,
                            target, "@assignment", "approved_source_paths")
        result = ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(claim))
        assert result is not None and "intentionally pending" in result[1]

    @pytest.mark.parametrize(("phase", "subject", "code", "structured", "defects", "kind"), [
        ("preflight", "red_exit_code", 1, True, (), FailureKind.FACT),
        ("recovery_preflight", "red_exit_code", 1, True, (), FailureKind.FACT),
        ("preflight", "missing implementation", 1, True, (), FailureKind.FACT),
        ("preflight", "red_report_defects", 1, True, (), FailureKind.FACT),
        ("preflight", "red_gate_integrity", 1, True, (), FailureKind.AUDIT_DISPUTE),
        ("preflight", "red_exit_code", 0, True, (), FailureKind.AUDIT_DISPUTE),
        ("preflight", "red_report_defects", 1, True, ("ImportError",), FailureKind.AUDIT_DISPUTE),
        ("preflight", "red_report_defects", 1, False, (), FailureKind.AUDIT_DISPUTE),
        ("final_review", "red_exit_code", 1, True, (), FailureKind.AUDIT_DISPUTE),
    ])
    def test_preflight_distinguishes_expected_red_from_audit_dispute(
            self, request_record: RoleRequest, phase: str, subject: str, code: int,
            structured: bool, defects: tuple[str, ...], kind: FailureKind) -> None:
        assessment = RedAssessment(code, structured, defects)
        request_record = replace(request_record, evidence=replace(request_record.evidence,
            phase=phase, red_gate=RedGateEvidence(assessment, (1,), code == 1 and not defects),
            red_evidence=('{"code":1,"output":"assertion failed"}',)))
        claim = ReviewClaim("claimed TDD discrepancy", "ENG-014", ClaimKind.AUDIT_DISCREPANCY,
                            subject, "@red", "0")
        result = ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(request_record, self._report(claim))
        assert result is not None and result[0] == kind
        semantic = replace(claim, kind=ClaimKind.SEMANTIC, finding="wrong test expectation")
        assert ReviewFacts(RegistryReader(), ReviewAuditFacts()).check(
            request_record, self._report(semantic)) is None

    def _report(self, claim: ReviewClaim) -> Review:
        return Review("reject", (claim.finding,), SolidAssessment(True, True, True, True, True),
                      True, True, False, (EvidenceItem(claim.criterion, "fixture"),), (claim,))
