import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.behaviour_campaign_services import (
    BehaviourCampaignServices,
)
from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.behaviour_completion import BehaviourCompletion
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.exceptions.engineering_error import EngineeringError


class BehaviourCampaign:
    def __init__(self, services: BehaviourCampaignServices) -> None:
        self.services = services

    def run(self, request: DeliveryRequest) -> str:
        tree = request.context.behaviour_tree
        if tree is None or request.context.specification is None:
            raise EngineeringError("Campaign requires a frozen behaviour hierarchy")
        for node in tree.nodes:
            if node.parent_id is None:
                request = self._visit(request, node.behaviour.id)
        final_tree = request.context.behaviour_tree
        completed = {item.behaviour_id for item in request.context.completed_behaviours}
        if final_tree is None or completed != {node.behaviour.id for node in final_tree.nodes}:
            raise EngineeringError("Campaign cannot accept incomplete behaviour coverage")
        context = replace(request.context, active_behaviour=None, parent_closure=False, architecture=None,
                          already_satisfied=False, red_gate=None, red_evidence=(), test_selectors=())
        result = self.services.verification.assess(replace(request, context=context, frozen=self._protected(request)))
        if isinstance(result, BehaviourSubdivision) or result.diagnostic:
            raise EngineeringError("Integrated assignment rejected: " + (
                result.diagnostic if not isinstance(result, BehaviourSubdivision) else "unexpected subdivision"))
        request.journal.record("accepted-manifest", json.dumps({
            item.path: item.digest for item in request.workspace.current_manifest().entries}))
        return "accepted"

    def _visit(self, request: DeliveryRequest, identifier: str) -> DeliveryRequest:
        tree = request.context.behaviour_tree
        assert tree is not None
        node = next(item for item in tree.nodes if item.behaviour.id == identifier)
        if node.child_ids:
            raise EngineeringError("Campaign cannot reopen a non-leaf as a new commission")
        request.workspace.assert_frozen(request.frozen)
        checkpoint = self.services.checkpoints.capture(request.root, request.journal.root / (identifier + "-baseline"))
        request.journal.record("behaviour-start", json.dumps({"id": identifier, "manifest": checkpoint.manifest.fingerprint}))
        focused = replace(request, context=replace(request.context, active_behaviour=node.behaviour))
        prepared = self.services.preparation.prepare(focused, checkpoint)
        outcome = prepared if isinstance(prepared, BehaviourSubdivision) else self.services.delivery.run(prepared)
        if isinstance(outcome, BehaviourSubdivision):
            self.services.checkpoints.restore(request.root, checkpoint)
            if request.workspace.current_manifest() != checkpoint.manifest:
                raise EngineeringError("Behaviour rollback did not preserve completed siblings")
            request.journal.record("behaviour-rollback", json.dumps({"id": identifier, "manifest": checkpoint.manifest.fingerprint}))
            request = replace(request, context=replace(request.context, behaviour_tree=outcome.tree))
            for child in outcome.child_ids:
                request = self._visit(request, child)
            return self._close(request, identifier)
        return self._complete(request, outcome)

    def _close(self, request: DeliveryRequest, identifier: str) -> DeliveryRequest:
        tree = request.context.behaviour_tree
        assert tree is not None
        parent = next(node for node in tree.nodes if node.behaviour.id == identifier)
        evidence = replace(request.context, active_behaviour=parent.behaviour, parent_closure=True,
                           subdivision_failure=parent.subdivision_failure)
        result = self.services.verification.assess(replace(request, context=evidence, frozen=self._protected(request)))
        if isinstance(result, BehaviourSubdivision) or result.diagnostic:
            raise EngineeringError("Original parent behaviour rejected after subdivision: " + identifier)
        completion = BehaviourCompletion(identifier, request.workspace.current_manifest().fingerprint, None,
                                         (), None, (), (), result.evidence.verification_codes, result.evidence.green_assessment)
        request.journal.record("parent-closed", json.dumps(asdict(completion)))
        return self._complete(request, completion)

    def _complete(self, request: DeliveryRequest, completion: BehaviourCompletion) -> DeliveryRequest:
        request.journal.record("behaviour-completed", json.dumps(asdict(completion)))
        contracts = completion.architecture.contracts if completion.architecture is not None else ()
        context = replace(request.context, completed_behaviours=(*request.context.completed_behaviours, completion))
        return replace(request, context=context, contracts=tuple(dict.fromkeys((*request.contracts, *contracts))),
                       frozen=self._protected(request))

    def _protected(self, request: DeliveryRequest) -> Manifest:
        policy = request.job.policy
        return Manifest(tuple(item for item in request.workspace.current_manifest().entries
            if not policy.matches(item.path, policy.source) or policy.matches(item.path, policy.tests)
            or policy.is_protected(item.path)))
