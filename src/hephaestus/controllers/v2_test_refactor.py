import ast
import json
from collections import Counter

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_test_refactor_services import V2TestRefactorServices
from hephaestus.data_classes.engineering.v2_test_repair_request import V2TestRepairRequest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2TestRefactor:
    def __init__(self, services: V2TestRefactorServices) -> None:
        self.services = services

    def repair(self, context: V2LeafContext, issues: tuple[str, ...]) -> V2LeafStep:
        request, state, tests = context.request, context.state, context.tests
        before = self.services.inventory.scan(request.root)
        if before.fingerprint != state.candidate:
            raise EngineeringError("V2 test repair has stale candidate")
        if (tests is None or tests.file.content is None or state.frozen_tests or request.recovery_seed is not None
                or state.test_refactors >= self.services.recovery.test_refactors
                or context.latest_run is None):
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 test repair unavailable or exhausted")
        source = (request.root / request.test_path).read_text(encoding="utf-8")
        if source != tests.file.content:
            raise EngineeringError("V2 provisional test content differs from verified artifact")
        prefix = "RUFF " + request.test_path + "::"
        finding = next((issue for issue in issues if issue.startswith("ENG-006 ")), "")
        finding = finding or next((issue for issue in issues if issue.startswith(prefix)
                                  and "::@module " not in issue), "")
        method = self._method(source, finding)
        if method is None:
            return V2LeafStep(context, V2GateOutcome.INVALID, "; ".join(issues))
        group = next(group for group in context.behaviour_tests
                     if any(selector.endswith("::" + method.name) for selector in group.selectors))
        facts = (("selected_finding", finding), ("selected_method", ast.unparse(method)),
                 ("actual_tests", source), ("approved_symbols", json.dumps([symbol.id for symbol in tests.catalog])),
                 ("campaign_context", request.campaign_context))
        decision = self.services.reasoning.decide(V2Commission(V2ReasoningKind.TEST_REFACTOR, group.behaviour, facts))
        if self.services.inventory.scan(request.root) != before:
            raise EngineeringError("V2 test repair commission changed candidate")
        if (not isinstance(decision, V2ImplementationDecision) or len(decision.methods) != 1
                or decision.methods[0].method != method.name):
            raise EngineeringError("V2 test repair must supply only selected method logic")
        revised = self.services.compiler.compile(V2TestRepairRequest(context, decision.methods[0]))
        if revised.tests is None or revised.tests.file.content is None:
            raise EngineeringError("V2 test repair lost generated artifact")
        artifact = V2ArtifactRequest(request, before, V2ArtifactKind.TEST, replace_test=True)
        after = self.services.findings.preview(artifact, revised.tests.file)
        expected = Counter(issues)
        expected[finding] -= 1
        record = request.journal.record("v2-test-refactor", json.dumps({
            "selected": finding, "method": method.name, "before": issues, "after": after,
            "original_candidate": before.fingerprint}))
        if Counter(after) != +expected:
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 test repair did not remove exactly one finding" + ": " + repr((issues, after)), record.name)
        if any(group in context.rejected_oracles for group in revised.behaviour_tests):
            raise EngineeringError("V2 test repair restored previously vetoed tests")
        self.services.writer.apply(artifact, revised.tests.file)
        return V2LeafStep(revised, V2GateOutcome.PASS, evidence=record.name)

    def _method(self, source: str, finding: str) -> ast.FunctionDef | None:
        if not finding:
            return None
        methods = tuple(node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef))
        if finding.startswith("RUFF "):
            name = finding.split("::", 1)[1].split(" ", 1)[0]
            return next((node for node in methods if node.name == name), None)
        for node in methods:
            if finding in self.services.syntax.inspect(node, "test"):
                return node
        return None
