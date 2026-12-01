import ast
import re
from dataclasses import replace

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.oracle_facts import OracleFacts
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.exceptions.engineering_error import EngineeringError


class OracleReview:
    def context(self, request: RoleRequest) -> EvidenceContext:
        evidence = request.evidence
        gate = evidence.red_gate
        selectors = evidence.test_selectors
        if (evidence.active_behaviour is None or not selectors or gate is None
                or not gate.accepted or not gate.assessment.structured or gate.assessment.defects
                or gate.assessment.code not in gate.expected_codes):
            raise EngineeringError("Oracle requires accepted structured red evidence")
        outcomes = gate.assessment.outcomes
        if any(not any(identity.startswith(selector + ":") for identity, _ in outcomes)
               for selector in selectors):
            raise EngineeringError("Oracle evidence lacks commissioned test outcomes")
        sources = tuple((selector, self._source(request, selector)) for selector in selectors)
        missing = tuple(path for path in evidence.approved_source_paths
                        if not (request.root / request.policy.safe_path(path)).is_file())
        other = tuple((identity, status) for identity, status in outcomes
                      if not any(identity.startswith(selector + ":") for selector in selectors))
        facts = OracleFacts(missing, sources, other, gate)
        return replace(evidence, oracle_facts=facts)

    def assess(self, request: RoleRequest, decision: OracleDecision) -> TestAssessment:
        evidence = request.evidence
        focus, facts = evidence.active_behaviour, evidence.oracle_facts
        if focus is None or facts is None:
            raise EngineeringError("Missing controller-owned oracle facts")
        checks = (decision.correct_expectations, decision.relevant_to_behaviour,
                  decision.can_execute_after_implementation)
        reason = decision.reason.strip()
        if any(type(check) is not bool for check in checks) or not reason:
            raise EngineeringError("Oracle requires three booleans and a nonempty reason")
        passed = all(checks)
        methods = tuple(selector.rsplit("::", 1)[-1] for selector, _ in facts.selected_test_source)
        if not passed and not any(re.search(r"\b" + re.escape(method) + r"\b", reason) for method in methods):
            raise EngineeringError("Oracle rejection reason must identify an actual commissioned test method")
        trace = BehaviourTrace(focus.id, "Controller-commissioned selectors: " +
                               ", ".join(selector for selector, _ in facts.selected_test_source))
        return TestAssessment("pass" if passed else "fail", () if passed else (reason,), reason, (trace,))

    def _source(self, request: RoleRequest, selector: str) -> str:
        name, class_name, method = selector.split("::")
        path = request.root / request.policy.safe_path(name)
        if (not request.policy.matches(name, request.policy.tests) or not path.is_file()
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)):
            raise EngineeringError("Oracle test source is not an authorized regular file")
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for cls in tree.body:
            if isinstance(cls, ast.ClassDef) and cls.name == class_name:
                for node in cls.body:
                    if isinstance(node, ast.FunctionDef) and node.name == method:
                        return ast.get_source_segment(source, node) or ast.unparse(node)
        raise EngineeringError("Oracle test selector not found in current candidate: " + selector)
