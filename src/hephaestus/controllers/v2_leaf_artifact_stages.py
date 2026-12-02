import hashlib
import json
from dataclasses import asdict, replace

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_decision import V2CompositionDecision
from hephaestus.data_classes.architecture.v2_composition_plan import V2CompositionPlan
from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_leaf_artifact_services import V2LeafArtifactServices
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LeafArtifactStages:
    def __init__(self, services: V2LeafArtifactServices) -> None:
        self.services = services

    def design(self, context: V2LeafContext) -> V2LeafStep:
        request, before = context.request, self._manifest(context)
        if request.recovery_seed is not None:
            design = request.recovery_seed.design
            self._apply_design(context, design)
            return V2LeafStep(replace(context, design=design), V2GateOutcome.PASS)
        if request.existing is not None:
            path, package = request.policy.safe_path(request.source_path), request.policy.safe_path(request.package_root)
            if not path.is_relative_to(package):
                raise EngineeringError("V2 existing source is outside approved package")
            identity = ".".join((*path.relative_to(package).with_suffix("").parts, request.existing.class_name))
            design = self.services.design.compile(V2DesignRequest(
                request.root, request.policy, before, request.package_root, request.source_paths, request.source_path,
                V2BindingChoice(identity, request.existing.class_name), existing=request.existing))
            self._apply_design(context, design)
            return V2LeafStep(replace(context, design=design), V2GateOutcome.PASS)
        registry = self.services.registry.load(request.root)
        facts = (("campaign_context", request.campaign_context), ("registered_bindings", json.dumps([asdict(item) for item in registry.bindings])),
                 ("approved_target", request.source_path), ("approved_source_paths", json.dumps(request.source_paths)),
                 ("related_behaviours", json.dumps([asdict(item) for item in request.related_behaviours])))
        kind = V2ReasoningKind.COMPOSITION_DESIGN if request.composition is not None else V2ReasoningKind.DESIGN
        decision = self.services.reasoning.decide(V2Commission(kind, request.behaviour, facts, context.state.diagnostic))
        plan = None
        if request.composition is not None and isinstance(decision, V2CompositionDecision):
            plan = V2CompositionPlan(request.composition.protocol_path, request.composition.implementation_path,
                                     request.import_root, decision.intent)
            choice = decision.binding
        elif request.composition is None and isinstance(decision, V2BindingChoice):
            choice = decision
        else:
            raise EngineeringError("V2 Architect returned a foreign decision")
        self._manifest(context)
        design = self.services.design.compile(V2DesignRequest(
            request.root, request.policy, before, request.package_root,
            request.source_paths, request.source_path, choice, plan, import_root=request.import_root))
        self._apply_design(context, design)
        return V2LeafStep(replace(context, design=design), V2GateOutcome.PASS)

    def tests(self, context: V2LeafContext) -> V2LeafStep:
        self._manifest(context)
        return self.services.package_tests.render(context)

    def implementation(self, context: V2LeafContext) -> V2LeafStep:
        request, before, design = context.request, self._manifest(context), context.design
        if design is None or context.tests is None or context.latest_run is None or not context.state.frozen_tests:
            raise EngineeringError("V2 Developer requires frozen, verified tests and design")
        facts = (("campaign_context", request.campaign_context), ("approved_scaffold", design.deferred_scaffold.content or ""),
                 ("approved_composition", json.dumps([asdict(item) for item in design.composition_files])),
                 ("approved_methods", json.dumps(design.symbol.methods)),
                 ("frozen_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("test_evidence", json.dumps(asdict(context.latest_run))),
                 ("related_behaviours", json.dumps([asdict(item) for item in request.related_behaviours])))
        decision = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.IMPLEMENTATION, request.behaviour, facts, context.state.diagnostic))
        if not isinstance(decision, V2ImplementationDecision):
            raise EngineeringError("V2 Developer returned a foreign decision")
        self._manifest(context)
        change = self.services.implementation.compile(V2ImplementationRequest(design, decision.methods))
        if request.recovery_seed is not None and hashlib.sha256((change.content or "").encode()).hexdigest() in (
                request.recovery_seed.failed_sources):
            raise EngineeringError("V2 subdivision resubmitted previously rejected source")
        self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.SOURCE,
                                                    replace_source=design.existing_source), change)
        return V2LeafStep(context, V2GateOutcome.PASS)

    def _manifest(self, context: V2LeafContext) -> Manifest:
        manifest = self.services.inventory.scan(context.request.root)
        if manifest.fingerprint != context.state.candidate:
            raise EngineeringError("V2 stage has stale or mutated candidate")
        return manifest

    def _apply_design(self, context: V2LeafContext, design: V2DesignArtifacts) -> None:
        request, before = context.request, self._manifest(context)
        authority = request.composition
        paths = tuple(item.path for item in design.composition_files)
        expected = (authority.protocol_path, request.source_path) if authority is not None else ()
        if (paths != expected or design.symbol.path != request.implementation_path
                or design.existing_source != (request.existing is not None)):
            raise EngineeringError("V2 design exceeded exact composition authority")
        request.journal.record("v2-compiled-design", json.dumps(asdict(design)))
        if design.existing_source:
            if (design.registry_change.content != (request.root / "architecture.json").read_text(encoding="utf-8")
                    or design.deferred_scaffold.content != (request.root / request.source_path).read_bytes().decode("utf-8")):
                raise EngineeringError("V2 existing design differs from pinned source or registry")
            return
        self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.REGISTRY), design.registry_change)
        for change in design.composition_files:
            current = self.services.inventory.scan(request.root)
            self.services.writer.apply(V2ArtifactRequest(request, current, V2ArtifactKind.COMPOSITION), change)
