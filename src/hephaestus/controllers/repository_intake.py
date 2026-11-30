import json
from dataclasses import replace

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.intake_services import IntakeServices
from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.data_classes.reports.review import Review
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class RepositoryIntake:
    def __init__(self, team: TeamPort, services: IntakeServices) -> None:
        self.team = team
        self.services = services

    def inspect(self, request: NormalizationRequest) -> EvidenceContext:
        root, journal = request.prepared.candidate, request.journal
        issues = self.services.compliance.inspect(root)
        count = len(request.job.policy.verify) + 1
        if not issues:
            commands = self.services.quality.commands(root)
            codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                          for command in commands)
            count += len(codes)
            issues = tuple("Mandatory verification failed: " + " ".join(command)
                           for command, code in zip(commands, codes, strict=True) if code)
        journal.record("intake-compliance", json.dumps(issues))
        return replace(request.context,
                       task="Assess the existing repository against approved standards. No feature work.",
                       source_scope=("*.py",), test_scope=("*.py",), compliance_findings=issues,
                       verification_logs=journal.verification_logs(count),
                       mechanical_intake_passed=not issues)

    def review(self, request: NormalizationRequest, context: EvidenceContext) -> Review:
        if not context.mechanical_intake_passed or context.compliance_findings:
            raise EngineeringError("Independent intake requires established mechanical results")
        reconsiderations = request.job.policy.limits.intake_reconsiderations
        for attempt in range(reconsiderations + 1):
            review = self._review(request, context)
            if self.services.reports.review_approved(review):
                return review
            challenge = self._challenge(request, replace(context, intake_rejection=review))
            if challenge.assessment == "corroborated":
                return review
            if challenge.assessment == "audit_discrepancy" or attempt == reconsiderations:
                reason = "Unresolved intake disagreement: " + challenge.reason
                request.journal.record_escalation(Blocker("intake", reason, review))
                raise EngineeringError(reason)
            context = replace(context, intake_rejection=review, intake_challenge=challenge,
                              report_correction="")
        raise AssertionError("Unreachable intake challenge state")

    def _review(self, request: NormalizationRequest, context: EvidenceContext) -> Review:
        report = self.team.role(RoleRequest(Role.REVIEWER, request.prepared.candidate,
                                            request.journal, replace(context, phase="intake_review")))
        if not isinstance(report, Review):
            raise EngineeringError("Missing independent intake review")
        return report

    def _challenge(self, request: NormalizationRequest, context: EvidenceContext) -> IntakeChallenge:
        root = request.prepared.candidate
        response = self.team.role(RoleRequest(Role.ARCHITECT, root, request.journal,
                                              replace(context, phase="intake_challenge")))
        if not isinstance(response, IntakeChallenge):
            raise EngineeringError("Missing independent intake challenge")
        manifest = request.workspace.current_manifest()
        for citation in response.citations:
            path = root / Policy.safe_path(citation.path)
            if not manifest.contains(citation.path) or not path.is_file() or path.is_symlink():
                raise EngineeringError("Unverifiable intake citation: " + citation.path)
            try:
                content = path.read_bytes().decode("utf-8")
            except UnicodeError as error:
                raise EngineeringError("Nontext intake citation: " + citation.path) from error
            if not citation.excerpt.strip() or citation.excerpt not in content:
                raise EngineeringError("Intake citation does not match source: " + citation.path)
        return response
