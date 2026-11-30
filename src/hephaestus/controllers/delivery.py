import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.delivery_services import DeliveryServices
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class Delivery:
    def __init__(self, team: TeamPort, services: DeliveryServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: DeliveryRequest) -> str:
        checkpoint = self._capture(request, 0)
        for cycle in range(request.job.policy.limits.recovery_rounds + 1):
            if cycle:
                request = self.services.recovery.prepare(request, checkpoint)
                checkpoint = self._capture(request, cycle)
            if request.context.preflight is None:
                continue
            context = self._round(request, checkpoint)
            if context is None:
                return "accepted"
            request = replace(request, context=context)
        request.journal.record_escalation(Blocker("controller", "Correction budget exhausted",
            feedback=request.context.feedback, diagnosis=request.context.recovery_diagnosis))
        raise EngineeringError("Correction budget exhausted")

    def _capture(self, request: DeliveryRequest, cycle: int) -> Checkpoint:
        checkpoint = self.services.checkpoints.capture(
            request.root, request.journal.root / f"implementation-checkpoint-{cycle}")
        request.journal.record("checkpoint", json.dumps({
            "path": checkpoint.path.name, "manifest": checkpoint.manifest.fingerprint}))
        return checkpoint

    def _round(self, request: DeliveryRequest, checkpoint: Checkpoint) -> EvidenceContext | None:
        job, journal, workspace = request.job, request.journal, request.workspace
        baseline, root = request.baseline, request.root
        context = request.context
        for attempt in range(job.policy.max_attempts):
            if attempt and context.architecture is not None and context.architecture.steps:
                workspace.assert_frozen(request.frozen)
                self.services.checkpoints.restore(root, checkpoint)
                workspace.assert_frozen(request.frozen)
            context = replace(context, attempt=attempt + 1)
            try:
                implementation = self.services.steps.apply(request, context)
                changed = tuple(item.path for item in workspace.current_manifest().entries
                                if workspace.baseline.get(item.path) != item.digest
                                and not request.frozen.contains(item.path))
                self.services.standards.check(StandardsRequest(
                    baseline, root, changed, request.contracts, job.policy.exceptions))
                tests = tuple(item.path for item in request.frozen.entries
                              if item.path.startswith('tests/')
                              and workspace.baseline.get(item.path) is None)
                self.services.standards.check_tests(StandardsRequest(baseline, root, tests, (), ()))
                issues = self.services.compliance.inspect(root)
                if issues:
                    raise EngineeringError("Whole repository noncompliant: " + "; ".join(issues))
            except (EngineeringError, SyntaxError) as error:
                if journal.has_escalation():
                    raise
                context = self._failure(context, Feedback(str(error)))
                journal.record("rejected", json.dumps(str(error)))
                workspace.assert_frozen(request.frozen)
                continue
            workspace.assert_frozen(request.frozen)
            digest = workspace.current_manifest().fingerprint
            prior = next((item for item in context.failures if item.candidate_digest == digest), None)
            if prior is not None:
                journal.record("candidate-repeat", json.dumps(digest))
                context = replace(context, feedback=prior)
                continue
            codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                          for command in (*job.policy.verify, job.policy.red,
                                          *self.services.quality.commands(root)))
            evidence = replace(context, verification_codes=codes, developer_trace=implementation.trace,
                               candidate_diff=self.services.repository.diff(baseline, root),
                               verification_logs=journal.verification_logs(len(codes)))
            assessment = self.team.role(RoleRequest(Role.TESTER, root, journal,
                                                   replace(evidence, phase="test_review"), job.policy, workspace))
            if not isinstance(assessment, TestAssessment):
                raise EngineeringError("Tester did not assess candidate")
            review = self.team.role(RoleRequest(Role.REVIEWER, root, journal, replace(
                evidence, phase="final_review", test_assessment=assessment,
                developer_summary=implementation.summary), job.policy, workspace))
            if not isinstance(review, Review):
                raise EngineeringError("Reviewer did not assess candidate")
            workspace.assert_frozen(request.frozen)
            if (all(code == 0 for code in codes) and self.services.reports.test_approved(assessment)
                    and self.services.reports.review_approved(review)):
                journal.record("accepted-manifest", json.dumps({
                    item.path: item.digest for item in workspace.current_manifest().entries}))
                return None
            feedback = Feedback("Correction required", codes, assessment, review, evidence.verification_logs, digest)
            context = self._failure(context, feedback)
            journal.record("attempt-feedback", json.dumps(asdict(feedback)))
        return context

    def _failure(self, context: EvidenceContext, feedback: Feedback) -> EvidenceContext:
        return replace(context, feedback=feedback, failures=(*context.failures, replace(feedback, logs=())))
