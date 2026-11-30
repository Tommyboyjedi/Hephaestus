import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.focused_preparation_services import (
    FocusedPreparationServices,
)
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class FocusedPreparation:
    def __init__(self, team: TeamPort, services: FocusedPreparationServices) -> None:
        self.team = team
        self.services = services

    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        design = self._design(request, checkpoint)
        if isinstance(design, BehaviourSubdivision):
            return design
        focus = design.context.active_behaviour
        assert focus is not None
        before = self.services.checkpoints.capture(request.root, request.journal.root / (focus.id + "-pretest"))
        return self._tests(design, before)

    def _design(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        role = self._role(request, (Role.ARCHITECT, "design"))
        while True:
            result = self.team.commission(role)
            plan = result.response
            if isinstance(plan, BehaviourSubdivision):
                return plan
            if not isinstance(plan, ArchitectPlan):
                raise EngineeringError("Focused design must return an ArchitectPlan")
            try:
                scope = self.services.authority.approved_scope(plan, request.job.policy)
                self.services.registry.apply(request.root, RegistryUpdateRequest(
                    checkpoint.path, plan, request.job.policy, preserve_existing=True))
                plan = self.services.standards.prepare_design(request.root, plan)
                contracts = tuple(dict.fromkeys((*request.contracts, *plan.contracts)))
                if len({(c.implementation_file, c.implementation) for c in contracts}) != len(contracts):
                    raise EngineeringError("Focused design conflicts with an accepted contract")
            except (EngineeringError, ValueError, TypeError, KeyError) as error:
                correction = self._reject(role, (RoleFailure(
                    FailureKind.DESIGN_ARTIFACT, Role.ARCHITECT, "design", str(error), result.rejections), checkpoint))
                if isinstance(correction, BehaviourSubdivision):
                    return correction
                role = correction
                continue
            context = replace(request.context, architecture=plan, approved_source_paths=scope)
            return replace(request, context=context, scope=scope, contracts=contracts)

    def _tests(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        role = self._role(request, (Role.TESTER, "test_design"))
        while True:
            result = self.team.commission(role)
            tests = result.response
            if isinstance(tests, BehaviourSubdivision):
                return tests
            if not isinstance(tests, FileProposal):
                raise EngineeringError("Focused test design must return a FileProposal")
            selectors = self.services.focused_tests.apply(role, tests)
            paths = tuple(item.path for item in tests.files)
            request.workspace.assert_frozen(Manifest(tuple(
                item for item in checkpoint.manifest.entries if item.path not in paths)))
            logs: tuple[str, ...] = ()
            lint = self.team.verify(VerificationRequest(request.root, request.journal, self.services.quality.lint_command()))
            lint_evidence = request.journal.verification_logs(1)
            if lint not in (0, 1):
                raise EngineeringError("Mandatory lint execution failed: " + lint_evidence[0])
            try:
                if lint:
                    raise EngineeringError("Provisional Tester lint failed: " + lint_evidence[0])
                self.services.standards.check_tests(StandardsRequest(request.baseline, request.root, paths, (), (), request.scope))
            except (EngineeringError, SyntaxError) as error:
                diagnostic = str(error)
            else:
                assessment = self.team.verify_red(VerificationRequest(
                    request.root, request.journal, request.job.policy.red, selectors, allow_satisfied=True))
                logs = request.journal.verification_logs(1)
                expected = (0,) if assessment.code == 0 else request.job.policy.red_codes
                if assessment.structured and not assessment.defects and assessment.code in expected:
                    gate = RedGateEvidence(assessment, expected, True)
                    context = replace(request.context, test_selectors=selectors, test_rationale=tests.description,
                        test_trace=tests.trace, red_evidence=logs, red_gate=gate, already_satisfied=assessment.code == 0,
                        test_lint_evidence=lint_evidence)
                    policy = request.job.policy
                    frozen = Manifest(tuple(item for item in request.workspace.current_manifest().entries
                        if not policy.matches(item.path, policy.source) or policy.matches(item.path, policy.tests)
                        or policy.is_protected(item.path)))
                    return replace(request, context=context, frozen=frozen)
                diagnostic = "Invalid focused red evidence: " + "; ".join(assessment.defects) + f"; code={assessment.code}"
            correction = self._reject(replace(role, evidence=replace(role.evidence, rejected_tests=tests, red_evidence=logs)),
                (RoleFailure(FailureKind.TEST_ARTIFACT, Role.TESTER, "test_design", diagnostic, result.rejections), checkpoint))
            if isinstance(correction, BehaviourSubdivision):
                return correction
            role = correction
    def _role(self, request: DeliveryRequest, phase: tuple[Role, str]) -> RoleRequest:
        return RoleRequest(phase[0], request.root, request.journal, replace(request.context, phase=phase[1]),
                           request.job.policy, request.workspace)

    def _reject(self, role: RoleRequest, rejection: tuple[RoleFailure, Checkpoint]) -> RoleRequest | BehaviourSubdivision:
        failure, checkpoint = rejection
        role.journal.record("role-failure", json.dumps(asdict(failure)))
        self.services.checkpoints.restore(role.root, checkpoint)
        if role.workspace.current_manifest() != checkpoint.manifest:
            raise EngineeringError("Focused preparation checkpoint was not restored")
        if failure.correction >= role.policy.limits.report_corrections:
            return self.team.subdivide(role, failure)
        return replace(role, evidence=replace(role.evidence, prior_rejections=failure.correction + 1,
                                             report_correction=failure.diagnostic))
