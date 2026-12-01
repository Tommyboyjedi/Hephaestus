import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.functional_preparation_services import (
    FunctionalPreparationServices,
)
from hephaestus.data_classes.engineering.refactor_request import RefactorRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_dispute import TestDispute
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class FunctionalPreparation:
    def __init__(self, team: TeamPort, services: FunctionalPreparationServices) -> None:
        self.team = team
        self.services = services

    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        phase = "test_dispute_repair" if request.context.test_dispute is not None else "test_functional"
        role = self._role(request, (Role.TESTER, phase))
        while True:
            result = self.team.commission(role)
            tests = result.response
            if isinstance(tests, BehaviourSubdivision):
                return tests
            if not isinstance(tests, FileProposal):
                raise EngineeringError("Focused Tester must return a FileProposal")
            self._check_dispute(request, tests)
            selectors = self.services.focused_tests.apply(role, tests)
            paths = tuple(item.path for item in tests.files)
            request.workspace.assert_frozen(Manifest(tuple(
                item for item in checkpoint.manifest.entries if item.path not in paths)))
            candidate = replace(request, context=replace(request.context, test_selectors=selectors,
                report_correction="", prior_rejections=0, rejected_tests=None, oracle_assessment=None,
                oracle_facts=None))
            check = self.services.functional.red(candidate, tests)
            kind = FailureKind.MECHANICAL if check.diagnostic else FailureKind.TEST_ARTIFACT
            if not check.diagnostic:
                try:
                    check = self._oracle(replace(candidate, context=check.evidence))
                except Exception:
                    self.services.checkpoints.restore(request.root, checkpoint)
                    if request.workspace.current_manifest() != checkpoint.manifest:
                        raise EngineeringError("Oracle failure checkpoint was not restored")
                    raise
            if not check.diagnostic:
                revised = self.services.refactor.run(RefactorRequest(
                    replace(candidate, context=check.evidence), Role.TESTER, checkpoint, tests))
                policy = request.job.policy
                frozen = Manifest(tuple(item for item in request.workspace.current_manifest().entries
                    if not policy.matches(item.path, policy.source) or policy.matches(item.path, policy.tests)
                    or policy.is_protected(item.path)))
                return replace(revised, frozen=frozen, test_baseline=checkpoint)
            correction = self.services.recovery.correct(replace(role, evidence=replace(role.evidence, rejected_tests=tests,
                red_evidence=check.evidence.red_evidence)),
                (RoleFailure(kind, Role.TESTER, phase,
                             check.diagnostic, result.rejections), checkpoint))
            if isinstance(correction, BehaviourSubdivision):
                return correction
            role = correction

    def _oracle(self, request: DeliveryRequest) -> BehaviourCheck:
        assessment = self.team.role(self._role(request, (Role.REVIEWER, "oracle_review")))
        if not isinstance(assessment, TestAssessment):
            raise EngineeringError("Oracle review requires an independent test assessment")
        if assessment.verdict != "pass":
            return BehaviourCheck(request.context, "Independent test oracle rejected: " + "; ".join(assessment.findings))
        return BehaviourCheck(replace(request.context, oracle_assessment=assessment))

    def _role(self, request: DeliveryRequest, phase: tuple[Role, str]) -> RoleRequest:
        return RoleRequest(phase[0], request.root, request.journal, replace(request.context, phase=phase[1]),
                           request.job.policy, request.workspace)

    def reprepare(self, request: DeliveryRequest, dispute: TestDispute) -> DeliveryRequest | BehaviourSubdivision:
        checkpoint = request.test_baseline
        if checkpoint is None or request.test_proposal is None or request.test_revision:
            raise EngineeringError("Test dispute recovery budget or provenance exhausted")
        request.journal.record("test-dispute-authorized", json.dumps(asdict(dispute)))
        self.services.checkpoints.restore(request.root, checkpoint)
        if request.workspace.current_manifest() != checkpoint.manifest:
            raise EngineeringError("Pretest checkpoint not restored for dispute recovery")
        evidence = replace(request.context, test_dispute=dispute, rejected_tests=request.test_proposal,
            test_selectors=(), test_trace=(), red_gate=None, red_evidence=(), test_rationale="", oracle_facts=None,
            test_lint_evidence=(), oracle_assessment=None, preflight=None, already_satisfied=False,
            green_assessment=None, verification_codes=(), verification_logs=(), feedback=dispute.feedback,
            report_correction="Correct the independently established test oracle defect: "
                              + "; ".join(dispute.assessment.findings), prior_rejections=0)
        return self.prepare(replace(request, context=evidence, test_revision=1), checkpoint)

    def _check_dispute(self, request: DeliveryRequest, proposal: FileProposal) -> None:
        dispute, original = request.context.test_dispute, request.test_proposal
        if dispute is not None and (original is None or not self.services.assertions.preserve_uncontested(
                original, (proposal, dispute.failed_selectors))):
            raise EngineeringError("Test dispute correction changed uncontested test structure")
