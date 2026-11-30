from dataclasses import replace

from hephaestus.data_classes.engineering.behaviour_verification_services import (
    BehaviourVerificationServices,
)
from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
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
        request.workspace.assert_frozen(request.frozen)
        policy = request.job.policy
        context = request.context
        manifest = request.workspace.current_manifest()
        changed = tuple(item.path for item in manifest.entries
            if request.workspace.baseline.get(item.path) != item.digest
            and policy.matches(item.path, policy.source) and not policy.matches(item.path, policy.tests)
            and not policy.is_protected(item.path))
        try:
            self.services.standards.check(StandardsRequest(request.baseline, request.root, changed,
                                                           request.contracts, policy.exceptions))
            tests = tuple(item.path for item in manifest.entries if policy.matches(item.path, policy.tests)
                          and not request.workspace.baseline.contains(item.path))
            self.services.standards.check_tests(StandardsRequest(request.baseline, request.root, tests, (), ()))
            issues = self.services.compliance.inspect(request.root)
            if issues:
                raise EngineeringError("Whole repository noncompliant: " + "; ".join(issues))
        except (EngineeringError, SyntaxError) as error:
            return BehaviourCheck(context, str(error))
        selectors = tuple(dict.fromkeys((*context.test_selectors, *(
            selector for item in context.completed_behaviours for selector in item.test_selectors))))
        if not selectors:
            raise EngineeringError("Focused acceptance requires commissioned test identities")
        before = tuple(self.team.verify(VerificationRequest(request.root, request.journal, command))
                       for command in policy.verify)
        green = self.team.verify_red(VerificationRequest(request.root, request.journal, policy.red,
                                                         selectors, allow_satisfied=True, require_green=True))
        after = tuple(self.team.verify(VerificationRequest(request.root, request.journal, command))
                      for command in self.services.quality.commands(request.root))
        codes = (*before, green.code, *after)
        evidence = replace(context, verification_codes=codes, green_assessment=green,
                           verification_logs=request.journal.verification_logs(len(codes)),
                           candidate_diff=self.services.repository.diff(request.baseline, request.root),
                           prior_rejections=0, report_correction="", feedback=None)
        if any(codes) or not green.structured or green.defects:
            diagnostic = "Current verification failed"
            if not green.structured or green.defects:
                diagnostic += "; invalid cumulative green evidence: " + "; ".join(green.defects or ("Missing structured pytest results",))
            return BehaviourCheck(replace(evidence, feedback=Feedback(diagnostic, codes, logs=evidence.verification_logs)),
                                  diagnostic)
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
