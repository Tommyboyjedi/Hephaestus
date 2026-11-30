import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.recovery_services import RecoveryServices
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class Recovery:
    def __init__(self, team: TeamPort, services: RecoveryServices) -> None:
        self.team = team
        self.services = services

    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest:
        root, journal, workspace = request.root, request.journal, request.workspace
        workspace.assert_frozen(request.frozen)
        context = replace(request.context, phase="recovery_diagnosis",
                          candidate_diff=self.services.repository.diff(request.baseline, root))
        diagnosis = self.team.role(RoleRequest(Role.REVIEWER, root, journal, context,
                                               request.job.policy, workspace))
        if not isinstance(diagnosis, RecoveryDiagnosis):
            raise EngineeringError("Recovery requires an independent root cause diagnosis")
        journal.record("recovery-diagnosis", json.dumps(asdict(diagnosis)))
        if diagnosis.owner in ("technical", "requester"):
            journal.record_escalation(Blocker("reviewer", diagnosis.reason,
                                             feedback=context.feedback, diagnosis=diagnosis))
            raise EngineeringError(diagnosis.reason)
        self.services.checkpoints.restore(root, checkpoint)
        workspace.assert_frozen(request.frozen)
        context = replace(context, recovery_diagnosis=diagnosis, preflight=None, candidate_diff="",
                          verification_codes=(), verification_logs=(), completed_steps=(), developer_trace=())
        request = replace(request, context=context)
        try:
            if diagnosis.owner == "architect":
                request = self._replan(request)
            elif diagnosis.owner == "tester":
                request = self._supplement_tests(request)
            return self._preflight(request)
        except (EngineeringError, SyntaxError) as error:
            if not journal.has_escalation():
                journal.record_escalation(Blocker(diagnosis.owner, str(error),
                    feedback=context.feedback, diagnosis=diagnosis))
            raise

    def _replan(self, request: DeliveryRequest) -> DeliveryRequest:
        original = request.context.architecture
        plan = self._role(request, (Role.ARCHITECT, "recovery_design"))
        if original is None or not isinstance(plan, ArchitectPlan):
            raise EngineeringError("Recovery architecture missing")
        scope = self.services.authority.approved_scope(plan, request.job.policy)
        if (set(scope) != set(request.scope) or plan.invariants != original.invariants
                or plan.acceptance != original.acceptance):
            raise EngineeringError("Recovery cannot change scope, invariants or acceptance without requester approval")
        self.services.registry.apply(request.root, RegistryUpdateRequest(
            request.baseline, plan, request.job.policy))
        request.workspace.assert_frozen(Manifest(tuple(item for item in request.frozen.entries
                                                       if item.path != "architecture.json")))
        frozen = request.workspace.freeze_tests()
        return replace(request, scope=scope, contracts=plan.contracts, frozen=frozen,
                       context=replace(request.context, architecture=plan, approved_source_paths=scope))

    def _supplement_tests(self, request: DeliveryRequest) -> DeliveryRequest:
        response = self._role(request, (Role.TESTER, "recovery_test_design"))
        if not isinstance(response, FileProposal):
            raise EngineeringError("Recovery tester must propose additional tests")
        added = request.workspace.apply(Role.TESTER, response)
        self.services.standards.check_tests(StandardsRequest(request.baseline, request.root,
                                                            added, (), (), request.scope))
        request.workspace.assert_frozen(request.frozen)
        return replace(request, frozen=request.workspace.freeze_tests(), context=replace(
            request.context, test_trace=response.trace,
            test_rationale=request.context.test_rationale + "; " + response.description))

    def _preflight(self, request: DeliveryRequest) -> DeliveryRequest:
        paths = tuple(item.path for item in request.frozen.entries
                      if request.job.policy.matches(item.path, request.job.policy.tests)
                      and not (request.baseline / item.path).is_file())
        assessment = self.team.verify_red(VerificationRequest(
            request.root, request.journal, request.job.policy.red, paths))
        if assessment.structured and (assessment.defects or assessment.code not in request.job.policy.red_codes):
            reason = "Invalid recovery red tests: " + "; ".join(assessment.defects)
            request.journal.record_escalation(Blocker(Role.TESTER.value, reason))
            raise EngineeringError(reason)
        code = assessment.code
        gate = RedGateEvidence(assessment, request.job.policy.red_codes, code in request.job.policy.red_codes)
        context = replace(request.context, phase="recovery_preflight", red_gate=gate,
                          red_evidence=request.journal.verification_logs(1),
                          candidate_diff=self.services.repository.diff(request.baseline, request.root))
        review = self.team.role(RoleRequest(Role.REVIEWER, request.root, request.journal, context,
                                            request.job.policy, request.workspace))
        if (code not in request.job.policy.red_codes or not isinstance(review, Review)
                or not self.services.reports.review_approved(review)):
            request.journal.record_escalation(Blocker("reviewer", "Recovery preflight rejected",
                review if isinstance(review, Review) else None, context.feedback, context.recovery_diagnosis))
            raise EngineeringError("Recovery preflight rejected")
        return replace(request, context=replace(context, preflight=review))

    def _role(self, request: DeliveryRequest, assignment: tuple[Role, str]) -> RoleResponse:
        role, phase = assignment
        return self.team.role(RoleRequest(role, request.root, request.journal,
                                          replace(request.context, phase=phase), request.job.policy, request.workspace))
