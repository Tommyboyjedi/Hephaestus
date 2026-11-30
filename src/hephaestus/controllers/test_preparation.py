import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.test_preparation_services import TestPreparationServices
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class TestPreparation:
    def __init__(self, team: TeamPort, services: TestPreparationServices) -> None:
        self.team = team
        self.services = services

    def prepare(self, request: DeliveryRequest) -> DeliveryRequest:
        journal, root, workspace = request.journal, request.root, request.workspace
        checkpoint = self.services.checkpoints.capture(root, journal.root / "test-preparation-checkpoint")
        context = replace(request.context, phase="test_design")
        journal.record("checkpoint", json.dumps({
            "path": checkpoint.path.name, "manifest": checkpoint.manifest.fingerprint}))
        for attempt in range(request.job.policy.limits.test_artifact_corrections + 1):
            tests = self.team.role(RoleRequest(Role.TESTER, root, journal, context, request.job.policy, workspace))
            if not isinstance(tests, FileProposal):
                raise EngineeringError("Tester did not propose tests")
            added = workspace.apply(Role.TESTER, tests)
            try:
                self.services.standards.check_tests(StandardsRequest(request.baseline, root, added, (), (), request.scope))
            except (EngineeringError, SyntaxError) as error:
                assessment = RedAssessment(-1, True, (str(error),))
                logs: tuple[str, ...] = ()
            else:
                assessment = self.team.verify_red(VerificationRequest(root, journal, request.job.policy.red, added))
                logs = journal.verification_logs(1)
            workspace.assert_frozen(request.frozen)
            if not assessment.structured or (
                    not assessment.defects and assessment.code in request.job.policy.red_codes):
                accepted = assessment.code in request.job.policy.red_codes
                gate = RedGateEvidence(assessment, request.job.policy.red_codes, accepted)
                feedback = None if accepted else Feedback(
                    "New tests did not produce expected red result")
                return replace(request, frozen=workspace.freeze_tests(), context=replace(
                    context, test_rationale=tests.description, test_trace=tests.trace, red_evidence=logs, red_gate=gate,
                    report_correction="", feedback=feedback, rejected_tests=None))
            diagnostic = "; ".join((*assessment.defects,
                f"Red exit code {assessment.code}; expected {request.job.policy.red_codes}"))
            journal.record("role-failure", json.dumps(asdict(RoleFailure(
                FailureKind.TEST_ARTIFACT, Role.TESTER, "test_design", diagnostic, attempt))))
            self.services.checkpoints.restore(root, checkpoint)
            workspace.assert_frozen(request.frozen)
            if attempt >= request.job.policy.limits.test_artifact_corrections:
                reason = "Provisional test correction exhausted: " + diagnostic
                journal.record_escalation(Blocker(Role.TESTER.value, reason))
                raise EngineeringError(reason)
            context = replace(context, report_correction=diagnostic, red_evidence=logs, rejected_tests=tests,
                              feedback=Feedback("Rejected provisional tests", (assessment.code,), logs=logs))
        raise EngineeringError("Invalid provisional test correction budget")
