import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext
from hephaestus.data_classes.engineering.v2_campaign_delivery_services import (
    V2CampaignDeliveryServices,
)
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.engineering.v2_subdivision_request import V2SubdivisionRequest
from hephaestus.data_classes.engineering.v2_work_package import V2WorkPackage
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError


class V2CampaignDelivery:
    def __init__(self, services: V2CampaignDeliveryServices) -> None:
        self.services = services

    def deliver(self, context: V2CampaignContext) -> V2CampaignContext:
        request = context.request
        current = context.current
        results = []
        for package in context.plan.packages:
            if self.services.inventory.scan(request.root) != current:
                raise EngineeringError("V2 campaign candidate changed between packages")
            directory = request.journal.root / package.id
            directory.mkdir()
            journal = self.services.journal_factory(directory)
            behaviours = tuple(item.behaviour for item in package.behaviours)
            leaf = V2LeafRequest(request.root, journal, request.policy, current, behaviours[0],
                                 request.package_root, request.import_root, package.target.source_path,
                                 package.target.test_path, request.existing_symbols, request.require_find_spec,
                                 behaviours[1:], json.dumps(asdict(context.plan.specification)),
                                 composition=package.target.composition, existing=package.target.existing)
            result = self.services.factory.run(leaf, self.services.inputs)
            if result.state.phase == V2LeafPhase.SUBDIVISION_REQUIRED and len(package.behaviours) == 1:
                result = self._recover(package, V2SubdivisionRequest(leaf, package.behaviours[0], result))
            results.append(result)
            after = self.services.inventory.scan(request.root)
            request.journal.record("v2-campaign-package", json.dumps({
                "package": package.id, "before": current.fingerprint, "after": after.fingerprint,
                "result": asdict(result)}))
            if result.state.phase != V2LeafPhase.VERIFIED:
                return replace(context, current=after, packages=tuple(results))
            if (result.verified_behaviours != (*tuple(item.id for item in behaviours), *result.subdivision_children)
                    or result.state.candidate != after.fingerprint
                    or result.state.baseline != current.fingerprint):
                raise EngineeringError("V2 package result does not match commissioned behaviour or manifest")
            changed = "architecture.json" if leaf.existing is None else leaf.source_path
            retained = Manifest(tuple(item for item in current.entries if item.path != changed))
            allowed = {path for path in (*package.target.source_paths, package.target.test_path)
                       if not current.contains(path)}
            if leaf.existing is not None and (not after.contains(changed) or after.get(changed) == current.get(changed)):
                raise EngineeringError("V2 existing source delivery did not change commissioned source")
            added = {item.path for item in after.entries if not current.contains(item.path)}
            if not after.includes(retained) or added != allowed:
                raise EngineeringError("V2 package changed previous delivery or exceeded authority")
            current = after
        return replace(context, current=current, packages=tuple(results))

    def _recover(self, package: V2WorkPackage, request: V2SubdivisionRequest) -> V2LeafResult:
        leaf, failed = request.leaf, request.failed
        leaf.journal.record("v2-subdivision-trigger", json.dumps(asdict(failed)))
        children = self.services.subdivision.plan(request)
        if not children:
            return failed
        directory = leaf.journal.root.parent / (package.id + "-subdivision")
        directory.mkdir()
        retry = replace(leaf, journal=self.services.journal_factory(directory),
                        related_behaviours=children, recovery_seed=failed.recovery_seed)
        result = self.services.factory.run(retry, self.services.inputs)
        identifiers = tuple(child.id for child in children)
        if result.state.phase == V2LeafPhase.VERIFIED:
            if result.verified_behaviours != (leaf.behaviour.id, *identifiers):
                raise EngineeringError("V2 subdivision did not independently verify parent and children")
            leaf.journal.record("v2-subdivision-closed", json.dumps({
                "parent": leaf.behaviour.id, "children": identifiers, "candidate": result.state.candidate}))
        return replace(result, subdivision_children=identifiers)
