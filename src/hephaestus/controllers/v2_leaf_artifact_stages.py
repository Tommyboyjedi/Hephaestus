import json
from dataclasses import asdict, replace

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_leaf_artifact_services import V2LeafArtifactServices
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_test_decision import V2TestDecision
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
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
        registry = self.services.registry.load(request.root)
        facts = (("registered_bindings", json.dumps([asdict(item) for item in registry.bindings])),
                 ("approved_target", request.source_path))
        choice = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.DESIGN, request.behaviour, facts, context.state.diagnostic))
        if not isinstance(choice, V2BindingChoice):
            raise EngineeringError("V2 Architect returned a foreign decision")
        self._manifest(context)
        design = self.services.design.compile(V2DesignRequest(
            request.root, request.policy, before, request.package_root,
            (request.source_path,), request.source_path, choice))
        self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.REGISTRY),
                                   design.registry_change)
        return V2LeafStep(replace(context, design=design), V2GateOutcome.PASS)

    def tests(self, context: V2LeafContext) -> V2LeafStep:
        request, before, design = context.request, self._manifest(context), context.design
        if design is None:
            raise EngineeringError("V2 test commission requires compiled design")
        symbols = V2SymbolRequest(request.root, request.policy, (*request.existing_symbols, design.symbol),
                                  (request.source_path,), request.import_root, before)
        catalog = self.services.symbols.build(symbols)
        facts = (("approved_symbols", json.dumps([asdict(symbol) for symbol in catalog])),
                 ("approved_scaffold", design.deferred_scaffold.content or ""),
                 ("implementation_absent", "true"))
        decision = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.TESTS, request.behaviour, facts, context.state.diagnostic))
        if not isinstance(decision, V2TestDecision):
            raise EngineeringError("V2 Tester returned a foreign decision")
        self._manifest(context)
        rendered = self.services.tests.compile(V2TestRenderRequest(
            symbols, request.baseline, request.behaviour.id, request.test_path,
            decision.scenarios, request.require_find_spec))
        self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.TEST), rendered.file)
        return V2LeafStep(replace(context, tests=rendered, latest_run=None), V2GateOutcome.PASS)

    def implementation(self, context: V2LeafContext) -> V2LeafStep:
        request, before, design = context.request, self._manifest(context), context.design
        if design is None or context.tests is None or context.latest_run is None or not context.state.frozen_tests:
            raise EngineeringError("V2 Developer requires frozen, verified tests and design")
        facts = (("approved_scaffold", design.deferred_scaffold.content or ""),
                 ("frozen_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("test_evidence", json.dumps(asdict(context.latest_run))))
        decision = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.IMPLEMENTATION, request.behaviour, facts, context.state.diagnostic))
        if not isinstance(decision, V2ImplementationDecision):
            raise EngineeringError("V2 Developer returned a foreign decision")
        self._manifest(context)
        change = self.services.implementation.compile(V2ImplementationRequest(design, decision.methods))
        self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.SOURCE), change)
        return V2LeafStep(context, V2GateOutcome.PASS)

    def _manifest(self, context: V2LeafContext) -> Manifest:
        manifest = self.services.inventory.scan(context.request.root)
        if manifest.fingerprint != context.state.candidate:
            raise EngineeringError("V2 stage has stale or mutated candidate")
        return manifest
