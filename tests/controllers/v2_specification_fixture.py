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
        functional = "REQ-002.02"
        behaviours: list[dict[str, object]] = [
            {"given": "Unicode uppercase text", "when": "Format text", "then": "Return str.lower()",
             "requirements": [functional]},
            {"given": "Empty text", "when": "Format text", "then": "Return empty string",
             "requirements": [functional]},
            {"given": "Report and either formatter", "when": "Render text", "then": "Use the same abstraction",
             "requirements": ["REQ-002.09"]},
        ]
        behaviours.extend(
            {"given": f"Distinct uppercase input {index}", "when": "Format text",
             "then": f"Return lowercase input {index}", "requirements": [functional]}
            for index in range(len(behaviours), self.count))
        constraints = [{"requirement": identifier, "kind": kind} for identifier, kind in self._constraints()]
        context = ["REQ-001.01"]
        if self.mode == "context_prose" and not commission.correction:
            context = ["Preserve existing classes and tests"]
        if self.mode == "missing":
            constraints = [item for item in constraints if item["requirement"] != "REQ-002.06"]
        if self.mode == "foreign":
            behaviours[0]["requirements"] = ["REQ-999.01"]
        if self.mode == "foreign_quote":
            behaviours[0]["requirements"] = ["Return Python str.lower() for ... Unicode"]
        if self.mode == "old_quote" and not commission.correction:
            behaviours[0]["requirements"] = [{"requirement": functional, "excerpt": "Return Python str.lower() for ... Unicode"}]
        if self.mode == "duplicate":
            behaviours.append(behaviours[0])
        if self.mode == "overlap":
            context.append(functional)
        if self.mode == "invented_id":
            behaviours[0]["id"] = "BH-999"
        if self.mode == "ungrounded":
            behaviours[0]["requirements"] = []
        if self.mode == "obligation_duplicate":
            constraints.append(constraints[0])
        if self.mode == "ownership_overlap":
            behaviours[0]["requirements"] = [constraints[0]["requirement"]]
        if self.mode == "wrong_kind":
            constraints[0]["kind"] = "tester"
        return json.dumps({"behaviours": behaviours, "constraints": constraints, "context": context})

    def _constraints(self) -> tuple[tuple[str, str], ...]:
        return (
            ("REQ-002.01", "architecture"),
            ("REQ-002.03", "preservation"),
            ("REQ-002.04", "architecture"),
            ("REQ-002.05", "preservation"),
            ("REQ-002.06", "verification"),
            ("REQ-002.07", "verification"),
            ("REQ-002.08", "verification"),
            ("REQ-003.01", "architecture"),
            ("REQ-003.02", "preservation"),
            ("REQ-003.03", "architecture"),
        )
