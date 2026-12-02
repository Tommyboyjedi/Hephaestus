import json

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2SpecificationFixture:
    def __init__(self, mode: str = "success", count: int = 3) -> None:
        self.mode = mode
        self.count = count
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        if commission.kind == V2ReasoningKind.SPECIFICATION_REVIEW:
            return json.dumps({"complete": self.mode != "veto", "faithful": True,
                               "minimal": True, "reason": "Independent specification assessment"})
        functional = {"requirement": "REQ-002",
                      "excerpt": "Return Python str.lower() for empty strings, Unicode and ordinary input."}
        behaviours: list[dict[str, object]] = [
            {"given": "Unicode uppercase text", "when": "Format text", "then": "Return str.lower()",
             "requirements": [functional]},
            {"given": "Empty text", "when": "Format text", "then": "Return empty string",
             "requirements": [functional]},
            {"given": "Report and either formatter", "when": "Render text", "then": "Use the same abstraction",
             "requirements": [{"requirement": "REQ-002",
                               "excerpt": "Test substitution through Report with both formatters."}]},
        ]
        behaviours.extend(
            {"given": f"Distinct uppercase input {index}", "when": "Format text",
             "then": f"Return lowercase input {index}", "requirements": [functional]}
            for index in range(len(behaviours), self.count))
        constraints = [{"requirement": identifier, "kind": kind, "excerpt": excerpt}
                       for identifier, kind, excerpt in self._constraints()]
        context = ["REQ-001"]
        if self.mode == "context_prose" and not commission.correction:
            context = ["Preserve existing classes and tests"]
        if self.mode == "missing":
            constraints = [item for item in constraints if item["requirement"] != "REQ-003"]
        if self.mode == "foreign":
            behaviours[0]["requirements"] = [{**functional, "requirement": "REQ-999"}]
        if self.mode == "foreign_quote":
            behaviours[0]["requirements"] = [{**functional, "excerpt": "Invented requirement"}]
        if self.mode == "duplicate":
            behaviours.append(behaviours[0])
        if self.mode == "overlap":
            context.append("REQ-002")
        if self.mode == "invented_id":
            behaviours[0]["id"] = "BH-999"
        if self.mode == "ungrounded":
            behaviours[0]["requirements"] = []
        if self.mode == "obligation_duplicate":
            constraints.append(constraints[0])
        if self.mode == "ownership_overlap":
            behaviours[0]["requirements"] = [{key: value for key, value in constraints[0].items() if key != "kind"}]
        if self.mode == "wrong_kind":
            constraints[0]["kind"] = "tester"
        return json.dumps({"behaviours": behaviours, "constraints": constraints, "context": context})

    def _constraints(self) -> tuple[tuple[str, str, str], ...]:
        return (
            ("REQ-002", "architecture", "Add LowerFormatter in src/demo/services/lower_formatter.py implementing the existing Formatter Protocol in src/demo/interfaces/formatter.py."),
            ("REQ-002", "preservation", "Existing UpperFormatter and Report behaviour must remain unchanged."),
            ("REQ-002", "architecture", "Report in src/demo/services/report.py must consume the same abstraction."),
            ("REQ-002", "preservation", "No new dependencies, existing test modifications, verification changes or separate abstraction."),
            ("REQ-002", "verification", "Add tests/services/test_lower_formatter.py containing class TestLowerFormatter with typed test methods."),
            ("REQ-002", "verification", 'To obtain an assertion failure on the baseline, use importlib.util.find_spec on "src.demo.services.lower_formatter", assert it exists, then import the class inside the test.'),
            ("REQ-002", "verification", "Do not cause a collection/import failure."),
            ("REQ-003", "architecture", "The architect must include a complete architecture_manifest extending the existing architecture.json with LowerFormatter registered against interfaces.formatter.Formatter and its existing consumer services.report.Report."),
            ("REQ-003", "preservation", "The original bindings and tests must be retained."),
            ("REQ-003", "architecture", "Do not list architecture.json in source_paths: the controller applies the architect's proposed manifest after commissioning."),
        )
