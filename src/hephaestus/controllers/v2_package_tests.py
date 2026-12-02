import hashlib
import json
from dataclasses import asdict, replace

from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_behaviour_tests import V2BehaviourTests
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_import_normalization_request import (
    V2ImportNormalizationRequest,
)
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_package_test_services import V2PackageTestServices
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.engineering.v2_test_decision import V2TestDecision
from hephaestus.data_classes.engineering.v2_test_rejection import V2TestRejection
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2PackageTests:
    def __init__(self, services: V2PackageTestServices) -> None:
        self.services = services

    def render(self, context: V2LeafContext) -> V2LeafStep:
        request, design = context.request, context.design
        before = self.services.inventory.scan(request.root)
        if design is None or before.fingerprint != context.state.candidate or before.contains(request.test_path):
            raise EngineeringError("V2 package tests require design and clean test target")
        declarations = (*request.existing_symbols, design.symbol)
        if design.existing_source:
            declarations = tuple(item for item in request.existing_symbols
                                 if (item.path, item.name) != (design.symbol.path, design.symbol.name)) + (design.symbol,)
        if request.composition is not None:
            consumer = design.registry.bindings[-2].implementation.rsplit(".", 1)[-1]
            declarations += (V2SymbolDeclaration(request.source_path, consumer),)
        symbols = V2SymbolRequest(request.root, request.policy, declarations,
                                  request.source_paths, request.import_root, before)
        catalog = self.services.symbols.build(symbols)
        facts = (("campaign_context", json.dumps([asdict(item) for item in (request.behaviour, *request.related_behaviours)])),
                 ("approved_symbols", json.dumps([asdict(replace(symbol, methods=tuple(
                     method for method in symbol.methods if not method.startswith("_")))) for symbol in catalog])),
                 ("approved_scaffold", design.deferred_scaffold.content or ""),
                 ("approved_composition", json.dumps([asdict(item) for item in design.composition_files])),
                 ("implementation_absent", str(not design.existing_source).lower()),
                 ("approved_methods", json.dumps(design.symbol.methods)))
        groups: list[V2BehaviourTests] = []
        rendered: V2RenderedTests | None = None
        previous = ""
        behaviours = (request.behaviour, *request.related_behaviours)
        seed = request.recovery_seed
        if seed is not None:
            if tuple(group.behaviour for group in seed.groups) != (request.behaviour,) or seed.tests.catalog != catalog:
                raise EngineeringError("V2 subdivision parent or symbol identity changed")
            self.services.writer.apply(V2ArtifactRequest(request, before, V2ArtifactKind.TEST), seed.tests.file)
            before = self.services.inventory.scan(request.root)
            frozen = Manifest(tuple(item for item in before.entries if item.path != request.implementation_path))
            if frozen.fingerprint != seed.frozen_manifest:
                raise EngineeringError("V2 subdivision did not restore original frozen parent")
            groups.extend(seed.groups)
            previous = seed.tests.file.content or ""
            behaviours = request.related_behaviours
        for behaviour in behaviours:
            commission = V2Commission(V2ReasoningKind.TESTS, behaviour, facts, context.state.diagnostic)
            template = V2TestRenderRequest(replace(symbols, source_manifest=before), request.baseline,
                                           behaviour.id, request.test_path, (), request.require_find_spec, before)
            rendered = self._compile(context, (commission, template))
            artifact = V2ArtifactRequest(request, before, V2ArtifactKind.TEST, bool(groups))
            rendered = self.services.normalizer.normalize(V2ImportNormalizationRequest(artifact, rendered))
            content = rendered.file.content or ""
            if not content.startswith(previous):
                raise EngineeringError("V2 package compiler changed previously rendered methods")
            fingerprint = hashlib.sha256(content[len(previous):].strip().encode()).hexdigest()
            group = V2BehaviourTests(behaviour, rendered.selectors, fingerprint)
            if group in context.rejected_oracles:
                raise EngineeringError("V2 unchanged vetoed behaviour test cannot be resubmitted")
            self.services.writer.apply(artifact, rendered.file)
            request.journal.record("v2-behaviour-tests", json.dumps(asdict(group)))
            groups.append(group)
            previous = content
            before = self.services.inventory.scan(request.root)
        if rendered is None:
            raise EngineeringError("V2 package rendered no tests")
        combined = replace(rendered, selectors=tuple(selector for group in groups for selector in group.selectors))
        return V2LeafStep(replace(context, tests=combined, behaviour_tests=tuple(groups), latest_run=None),
                          V2GateOutcome.PASS)

    def _compile(self, context: V2LeafContext,
                 submission: tuple[V2Commission, V2TestRenderRequest]) -> V2RenderedTests:
        original, template = submission
        request, before = context.request, template.symbols.source_manifest
        budget = request.policy.limits.report_corrections
        if budget < 0:
            raise EngineeringError("V2 test submission correction budget must be nonnegative")
        current, corrections = original, 0
        while True:
            if self.services.inventory.scan(request.root) != before:
                raise EngineeringError("V2 package test candidate changed before commission")
            decision = self.services.reasoning.decide(current)
            if not isinstance(decision, V2TestDecision):
                raise EngineeringError("V2 Tester returned a foreign decision")
            if self.services.inventory.scan(request.root) != before:
                raise EngineeringError("V2 package test candidate changed during commission")
            result = self.services.compiler.propose(replace(template, scenarios=decision.scenarios))
            if self.services.inventory.scan(request.root) != before:
                raise EngineeringError("V2 provisional test compilation changed candidate")
            if not isinstance(result, V2TestRejection):
                return result
            exhausted = corrections >= budget
            request.journal.record("v2-test-submission-rejected", json.dumps({
                "behaviour": template.behaviour_id, "candidate": before.fingerprint, "corrections": corrections,
                "budget": budget, "exhausted": exhausted, "diagnostic": result.diagnostic}))
            if exhausted:
                raise EngineeringError(result.diagnostic)
            corrections += 1
            current = replace(original, correction=original.correction + "\nTest contract rejection: " + result.diagnostic)
