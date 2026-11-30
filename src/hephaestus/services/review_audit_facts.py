from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.enums.failure_kind import FailureKind


class ReviewAuditFacts:
    def check(self, request: RoleRequest, claim: ReviewClaim) -> tuple[FailureKind, str]:
        evidence = request.evidence
        if evidence.phase not in ("preflight", "recovery_preflight"):
            return FailureKind.AUDIT_DISPUTE, "Unresolved claimed audit discrepancy: " + claim.finding
        red_reference = claim.path == "@red" or (claim.path == "@assignment" and claim.locator in (
            "red_gate", "red_evidence", "approved_source_paths"))
        if not red_reference and claim.criterion != "ENG-014":
            return FailureKind.AUDIT_DISPUTE, "Unresolved claimed audit discrepancy: " + claim.finding
        gate = evidence.red_gate
        if gate is None:
            return FailureKind.AUDIT_DISPUTE, "Red-gate evidence unavailable: " + claim.finding
        if claim.subject == "red_exit_code":
            if gate.assessment.code in gate.expected_codes:
                return FailureKind.FACT, (
                    f"Preflight red exit code {gate.assessment.code} is expected by policy "
                    f"{gate.expected_codes}; it is not an audit discrepancy")
        elif claim.subject == "red_report_defects":
            if gate.assessment.structured and not gate.assessment.defects:
                return FailureKind.FACT, "Recorded structured red assessment contains no reported defects"
        elif claim.subject != "red_gate_integrity":
            return FailureKind.FACT, (
                "Unspecified preflight TDD audit discrepancy. Name red_exit_code, red_report_defects "
                "or red_gate_integrity and cite specific contrary evidence. Expected assertion failures "
                "and pending approved source are not defects; semantic test/design defects remain vetoes")
        return FailureKind.AUDIT_DISPUTE, "Unresolved claimed audit discrepancy: " + claim.finding
