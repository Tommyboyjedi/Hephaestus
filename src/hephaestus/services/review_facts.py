import hashlib
import json
from dataclasses import asdict

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.review_audit_facts_port import ReviewAuditFactsPort
from hephaestus.interfaces.validation.registry_port import RegistryPort


class ReviewFacts:
    def __init__(self, registry: RegistryPort, audit: ReviewAuditFactsPort) -> None:
        self.registry = registry
        self.audit = audit

    def check(self, request: RoleRequest, review: Review) -> tuple[FailureKind, str] | None:
        if tuple(item.finding for item in review.claims) != review.findings:
            return FailureKind.REPORT, "Each rejection finding requires one matching structured claim"
        criteria = {item.criterion for item in review.evidence}
        if any(item.criterion not in criteria for item in review.claims):
            return FailureKind.REPORT, "Review claim references an unknown criterion"
        faults: list[str] = []
        for claim in review.claims:
            try:
                self._citation(request, claim)
            except (EngineeringError, OSError, UnicodeError) as error:
                faults.append(claim.finding + ": " + str(error))
                continue
            failure = self._fact(request, claim)
            if failure is not None:
                if failure[0] == FailureKind.AUDIT_DISPUTE:
                    return failure
                faults.append(claim.finding + ": " + failure[1])
        return (FailureKind.FACT, "; ".join(faults)) if faults else None

    def _citation(self, request: RoleRequest, claim: ReviewClaim) -> None:
        if not claim.locator.strip() or not claim.subject.strip():
            raise EngineeringError("Empty review claim evidence")
        if claim.path == "@assignment":
            content = self._assignment(request, claim.locator)
        elif claim.path in ("@red", "@verification"):
            logs = (request.evidence.red_evidence if claim.path == "@red"
                    else request.evidence.verification_logs)
            index = self._offset(claim.locator)
            if index >= len(logs):
                raise EngineeringError("Unknown verification record: " + claim.path + ":" + claim.locator)
            content = logs[index]
        else:
            path = request.root / Policy.safe_path(claim.path)
            if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents):
                raise EngineeringError("Unverifiable review citation: " + claim.path)
            offset = self._offset(claim.locator)
            width = request.policy.limits.context_page_chars
            source = path.read_bytes().decode("utf-8")
            if offset % width or offset >= len(source):
                raise EngineeringError("Unknown repository page: " + claim.path + ":" + claim.locator)
            content = source[offset:offset + width]
        if not content.strip():
            raise EngineeringError("Empty referenced evidence")
        request.journal.record("review-citation", json.dumps({
            "path": claim.path, "locator": claim.locator, "subject": claim.subject,
            "sha256": hashlib.sha256(content.encode()).hexdigest()}))

    def _offset(self, locator: str) -> int:
        if not locator.isascii() or not locator.isdecimal() or len(locator) > 12:
            raise EngineeringError("Expected a nonnegative evidence offset or record index")
        return int(locator)

    def _assignment(self, request: RoleRequest, locator: str) -> str:
        fields = asdict(request.evidence)
        if locator not in fields or fields[locator] in (None, "", (), [], {}):
            raise EngineeringError("Unknown or empty assignment evidence field: " + locator)
        return json.dumps(fields[locator], ensure_ascii=False)

    def _fact(self, request: RoleRequest, claim: ReviewClaim) -> tuple[FailureKind, str] | None:
        if claim.kind == ClaimKind.NOMINAL_REQUIRED:
            return FailureKind.FACT, "Approved policy requires structural, not nominal, Protocol conformance"
        if claim.kind == ClaimKind.FACTORY_PROHIBITED:
            return FailureKind.FACT, "Approved policy permits concrete construction at the composition root"
        if claim.kind == ClaimKind.AUDIT_DISCREPANCY:
            return self.audit.check(request, claim)
        if claim.kind == ClaimKind.MISSING_BINDING:
            return self._binding(request, claim)
        if claim.kind == ClaimKind.MISSING_FILE:
            if (request.evidence.phase in ("preflight", "recovery_preflight")
                    and claim.subject in request.evidence.approved_source_paths):
                return FailureKind.FACT, "Authorized implementation is intentionally pending at preflight"
            try:
                subject = request.root / Policy.safe_path(claim.subject)
            except EngineeringError as error:
                return FailureKind.FACT, str(error)
            if subject.is_file():
                return FailureKind.FACT, "Claimed missing file exists: " + claim.subject
        return None

    def _binding(self, request: RoleRequest, claim: ReviewClaim) -> tuple[FailureKind, str] | None:
        try:
            registry = self.registry.load(request.root)
        except (OSError, ValueError, TypeError, KeyError) as error:
            return FailureKind.AUDIT_DISPUTE, "Unable to verify registry: " + str(error)
        if any(item.implementation == claim.subject for item in registry.bindings):
            return FailureKind.FACT, "Claimed missing binding exists: " + claim.subject
        if (any(item.name == claim.subject for item in registry.exceptions)
                or any(item.port == claim.subject for item in registry.bindings)):
            return FailureKind.FACT, "Subject is a registered exception or Protocol: " + claim.subject
        if request.evidence.mechanical_intake_passed:
            return FailureKind.AUDIT_DISPUTE, "Claim conflicts with established intake audit: " + claim.subject
        return None
