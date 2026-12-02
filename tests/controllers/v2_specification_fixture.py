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
        behaviours = [
            {"given": "Unicode uppercase text", "when": "Format text", "then": "Return str.lower()",
             "requirements": ["REQ-002"]},
            {"given": "Empty text", "when": "Format text", "then": "Return empty string",
             "requirements": ["REQ-002"]},
            {"given": "Report and either formatter", "when": "Render text", "then": "Use the same abstraction",
             "requirements": ["REQ-002"]},
        ]
        behaviours.extend(
            {"given": f"Distinct uppercase input {index}", "when": "Format text",
             "then": f"Return lowercase input {index}", "requirements": ["REQ-002"]}
            for index in range(len(behaviours), self.count))
        constraints, context = ["REQ-002", "REQ-003"], ["REQ-001"]
        if self.mode == "context_prose" and not commission.correction:
            context = ["Preserve existing classes and tests"]
        if self.mode == "missing":
            constraints.remove("REQ-003")
        if self.mode == "foreign":
            behaviours[0]["requirements"] = ["REQ-999"]
        if self.mode == "duplicate":
            behaviours.append(behaviours[0])
        if self.mode == "overlap":
            context.append("REQ-002")
        if self.mode == "invented_id":
            behaviours[0]["id"] = "BH-999"
        if self.mode == "ungrounded":
            behaviours[0]["requirements"] = []
        return json.dumps({"behaviours": behaviours, "constraints": constraints, "context": context})
