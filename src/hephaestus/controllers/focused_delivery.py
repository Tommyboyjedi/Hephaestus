import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.focused_delivery_services import FocusedDeliveryServices
from hephaestus.data_classes.engineering.refactor_request import RefactorRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.behaviour_completion import BehaviourCompletion
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.test_dispute import TestDispute
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class FocusedDelivery:
    def __init__(self, team: TeamPort, services: FocusedDeliveryServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: DeliveryRequest) -> BehaviourCompletion | BehaviourSubdivision:
        result = self._deliver(request)
        if isinstance(result, TestDispute):
            prepared = self.services.tests.reprepare(request, result)
            if isinstance(prepared, BehaviourSubdivision):
                return prepared
            result = self._deliver(prepared)
        if isinstance(result, TestDispute):
            raise EngineeringError("Independent test dispute recovery exhausted")
        return result

    def _deliver(self, request: DeliveryRequest) -> BehaviourCompletion | BehaviourSubdivision | TestDispute:
        evidence = replace(request.context, phase="preflight",
                           candidate_diff=self.services.repository.diff(request.baseline, request.root))
        role = RoleRequest(Role.REVIEWER, request.root, request.journal, evidence,
                           request.job.policy, request.workspace)
        review = self.team.role(role)
        if isinstance(review, BehaviourSubdivision):
            return review
        if not isinstance(review, Review) or not self.services.reports.review_approved(review):
            raise EngineeringError("Binding preflight veto: " + ("; ".join(review.findings) if isinstance(review, Review) else "missing review"))
        request = replace(request, context=replace(request.context, preflight=review))
        if request.context.already_satisfied:
            result = self.services.verification.assess(request)
            if isinstance(result, BehaviourSubdivision):
                return result
            if result.diagnostic:
                raise EngineeringError("Already-satisfied behaviour rejected: " + result.diagnostic)
            return self._completion(request, result)
        return self._implement(request)

    def _implement(self, request: DeliveryRequest) -> BehaviourCompletion | BehaviourSubdivision | TestDispute:
        focus = request.context.active_behaviour
        assert focus is not None
        label = focus.id + "-preimplementation" + ("-retest" if request.test_revision else "")
        checkpoint = self.services.checkpoints.capture(request.root, request.journal.root / label)
        role = RoleRequest(Role.DEVELOPER, request.root, request.journal, replace(request.context, phase="source_functional"),
                           request.job.policy, request.workspace)
        rejected: dict[str, BehaviourCheck] = {}
        while True:
            commission = self.team.commission(role)
            proposal = commission.response
            if isinstance(proposal, BehaviourSubdivision):
                return proposal
            if not isinstance(proposal, FileProposal):
                raise EngineeringError("Developer did not propose implementation")
            request.workspace.assert_frozen(request.frozen)
            request.workspace.apply(Role.DEVELOPER, proposal)
            request.workspace.assert_frozen(request.frozen)
            digest = request.workspace.current_manifest().fingerprint
            if digest in rejected:
                result = replace(rejected[digest], diagnostic="Previously rejected implementation repeated")
            else:
                result = self.services.functional.green(replace(request, context=replace(
                    request.context, developer_summary=proposal.description, developer_trace=proposal.trace)))
            if not result.diagnostic:
                revised = self.services.refactor.run(RefactorRequest(
                    replace(request, context=result.evidence), Role.DEVELOPER, checkpoint, proposal))
                final = self.services.verification.assess(revised)
                if isinstance(final, BehaviourSubdivision):
                    return final
                if final.diagnostic:
                    raise EngineeringError("Independent acceptance after refactoring failed: " + final.diagnostic)
                return self._completion(revised, final)
            rejected[digest] = result
            failure = RoleFailure(FailureKind.IMPLEMENTATION, Role.DEVELOPER, "source_functional",
                                  result.diagnostic, commission.rejections)
            request.journal.record("role-failure", json.dumps(asdict(failure)))
            exhausted = commission.rejections >= request.job.policy.limits.report_corrections
            try:
                dispute = self.services.disputes.assess(request, result) if exhausted else None
            finally:
                self.services.checkpoints.restore(request.root, checkpoint)
            if request.workspace.current_manifest() != checkpoint.manifest:
                raise EngineeringError("Implementation checkpoint was not restored")
            if dispute is not None:
                return dispute
            if exhausted:
                return self.team.subdivide(replace(role, evidence=replace(role.evidence, feedback=result.evidence.feedback)), failure)
            role = replace(role, evidence=replace(request.context, phase="source_functional",
                prior_rejections=commission.rejections + 1, report_correction=failure.diagnostic,
                feedback=result.evidence.feedback, rejected_report=proposal))

    def _completion(self, request: DeliveryRequest, check: BehaviourCheck) -> BehaviourCompletion:
        evidence = check.evidence
        assert evidence.active_behaviour is not None
        return BehaviourCompletion(evidence.active_behaviour.id, request.workspace.current_manifest().fingerprint,
            evidence.architecture, evidence.test_selectors, evidence.red_gate, evidence.test_trace,
            evidence.developer_trace, evidence.verification_codes, evidence.green_assessment)
