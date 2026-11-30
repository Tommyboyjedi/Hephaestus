import json
from dataclasses import asdict

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.validation.registry_port import RegistryPort


class ReviewFacts:
    def __init__(self, registry: RegistryPort) -> None:
        self.registry = registry

    def check(self, request: RoleRequest, review: Review) -> tuple[FailureKind, str] | None:
        if tuple(item.finding for item in review.claims) != review.findings:
            return FailureKind.REPORT, "Each rejection finding requires one matching structured claim"
        criteria = {item.criterion for item in review.evidence}
        if any(item.criterion not in criteria for item in review.claims):
            return FailureKind.REPORT, "Review claim references an unknown criterion"
        for claim in review.claims:
            try:
                self._citation(request, claim)
            except (EngineeringError, OSError, UnicodeError) as error:
                return FailureKind.FACT, str(error)
            failure = self._fact(request, claim)
            if failure is not None:
                return failure
        return None

    def _citation(self, request: RoleRequest, claim: ReviewClaim) -> None:
        if not claim.excerpt.strip() or not claim.subject.strip():
            raise EngineeringError("Empty review claim evidence")
        if claim.path == "@assignment":
            serialized = json.dumps(asdict(request.evidence), indent=2, ensure_ascii=False)
            if claim.excerpt not in serialized:
                raise EngineeringError("Review citation does not match assignment evidence")
            return
        path = request.root / Policy.safe_path(claim.path)
        if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents):
            raise EngineeringError("Unverifiable review citation: " + claim.path)
        if claim.excerpt not in path.read_bytes().decode("utf-8"):
            raise EngineeringError("Review citation does not match source: " + claim.path)

    def _fact(self, request: RoleRequest, claim: ReviewClaim) -> tuple[FailureKind, str] | None:
        if claim.kind == ClaimKind.NOMINAL_REQUIRED:
            return FailureKind.FACT, "Approved policy requires structural, not nominal, Protocol conformance"
        if claim.kind == ClaimKind.FACTORY_PROHIBITED:
            return FailureKind.FACT, "Approved policy permits concrete construction at the composition root"
        if claim.kind == ClaimKind.AUDIT_DISCREPANCY:
            return FailureKind.AUDIT_DISPUTE, "Unresolved claimed audit discrepancy: " + claim.finding
        if claim.kind == ClaimKind.MISSING_BINDING:
            return self._binding(request, claim)
        if claim.kind == ClaimKind.MISSING_FILE:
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
