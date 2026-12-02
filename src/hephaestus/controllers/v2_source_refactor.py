import ast
import json
from collections import Counter

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_source_refactor_services import V2SourceRefactorServices
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2SourceRefactor:
    def __init__(self, services: V2SourceRefactorServices) -> None:
        self.services = services

    def repair(self, context: V2LeafContext, issues: tuple[str, ...]) -> V2LeafStep:
        request, state, design = context.request, context.state, context.design
        before = self.services.inventory.scan(request.root)
        if before.fingerprint != state.candidate:
            raise EngineeringError("V2 source refactor has stale candidate")
        if (not issues or design is None or not state.frozen_tests
                or state.source_refactors >= self.services.recovery.source_refactors):
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 source refactor unavailable or exhausted")
        # Only violations located in this new source module and repairable through method bodies.
        module = request.implementation_path.removeprefix(request.package_root + "/").removesuffix(".py").replace("/", ".")
        static_prefixes = tuple(tool + " " + request.implementation_path + "::" for tool in ("RUFF", "MYPY"))
        finding = next((issue for issue in issues if issue.startswith(module + ": ")
                        and ("ENG-006 " in issue or "ENG-002 " in issue)), "")
        finding = finding or next((issue for issue in issues if issue.startswith(static_prefixes)
                                  and "::@module " not in issue), "")
        if not finding:
            return V2LeafStep(context, V2GateOutcome.INVALID, "; ".join(issues))
        source = (request.root / request.implementation_path).read_text(encoding="utf-8")
        facts = (("selected_finding", finding), ("actual_implementation", source),
                 ("approved_scaffold", design.deferred_scaffold.content or ""),
                 ("approved_methods", json.dumps(design.symbol.methods)),
                 ("frozen_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("campaign_context", request.campaign_context))
        decision = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.SOURCE_REFACTOR, request.behaviour, facts))
        if self.services.inventory.scan(request.root) != before:
            raise EngineeringError("V2 source refactor commission changed candidate")
        if not isinstance(decision, V2ImplementationDecision):
            raise EngineeringError("V2 source refactor returned foreign decision")
        change = self.services.compiler.compile(V2ImplementationRequest(design, decision.methods))
        changed = self._changed_methods(source, change.content or "")
        selected = finding.split("::", 1)[1].split(" ", 1)[0] if finding.startswith(static_prefixes) else ""
        if change.content is None or len(changed) != 1 or (selected and changed != (selected,)):
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 source refactor must change exactly one method")
        artifact = V2ArtifactRequest(request, before, V2ArtifactKind.SOURCE, replace_source=True)
        after = self.services.findings.preview(artifact, change)
        record = request.journal.record("v2-source-refactor", json.dumps({
            "selected": finding, "before": issues, "after": after,
            "original_candidate": before.fingerprint}))
        expected = Counter(issues)
        expected[finding] -= 1
        if Counter(after) != +expected:
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 source refactor did not remove exactly one finding" + ": " + repr((issues, after)),
                              record.name)
        self.services.writer.apply(artifact, change)
        return V2LeafStep(context, V2GateOutcome.PASS, evidence=record.name)

    def _changed_methods(self, before: str, after: str) -> tuple[str, ...]:
        original, revised = ast.parse(before), ast.parse(after)
        first = [node for node in ast.walk(original) if isinstance(node, ast.FunctionDef)]
        second = [node for node in ast.walk(revised) if isinstance(node, ast.FunctionDef)]
        if tuple(node.name for node in first) != tuple(node.name for node in second):
            raise EngineeringError("V2 source refactor changed approved method set")
        return tuple(left.name for left, right in zip(first, second, strict=True)
                     if ast.dump(left) != ast.dump(right))
