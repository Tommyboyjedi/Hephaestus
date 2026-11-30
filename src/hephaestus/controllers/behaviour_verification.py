from dataclasses import replace

from hephaestus.data_classes.engineering.behaviour_verification_services import (
    BehaviourVerificationServices,
)
from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class BehaviourVerification:
    def __init__(self, team: TeamPort, services: BehaviourVerificationServices) -> None:
        self.team = team
        self.services = services

    def assess(self, request: DeliveryRequest) -> BehaviourCheck | BehaviourSubdivision:
        functional = self.services.functional.green(request)
        if functional.diagnostic:
            return functional
        policy = request.job.policy
        additional = tuple(self.team.verify(VerificationRequest(request.root, request.journal, command))
                           for command in policy.verify)
        additional_logs = request.journal.verification_logs(len(additional))
        report = self.services.checks.source(request)
        manifest = request.workspace.current_manifest()
        evidence = replace(functional.evidence,
            verification_codes=(*functional.evidence.verification_codes, *additional, *report.codes),
            verification_logs=(*functional.evidence.verification_logs, *additional_logs, *report.logs),
            candidate_diff=self.services.repository.diff(request.baseline, request.root))
        codes = evidence.verification_codes
        if report.findings or any(additional):
            diagnostic = "; ".join(item.diagnostic for item in report.findings) or "Requester verification failed"
            return BehaviourCheck(replace(evidence, feedback=Feedback(diagnostic, codes,
                                  logs=evidence.verification_logs)), diagnostic)
        assessment = self.team.role(RoleRequest(Role.TESTER, request.root, request.journal,
            replace(evidence, phase="test_review"), policy, request.workspace))
        if isinstance(assessment, BehaviourSubdivision):
            return assessment
        if not isinstance(assessment, TestAssessment):
            raise EngineeringError("Tester did not assess the candidate")
        evidence = replace(evidence, test_assessment=assessment)
        review = self.team.role(RoleRequest(Role.REVIEWER, request.root, request.journal,
            replace(evidence, phase="final_review"), policy, request.workspace))
        if isinstance(review, BehaviourSubdivision):
            return review
        if not isinstance(review, Review):
            raise EngineeringError("Reviewer did not assess the candidate")
        request.workspace.assert_frozen(request.frozen)
        if not self.services.reports.test_approved(assessment) or not self.services.reports.review_approved(review):
            diagnostic = "; ".join((*assessment.findings, *review.findings)).strip() or "Independent acceptance not established"
            return BehaviourCheck(replace(evidence, feedback=Feedback(
                diagnostic, codes, assessment, review, evidence.verification_logs, manifest.fingerprint)), diagnostic)
        return BehaviourCheck(evidence)
