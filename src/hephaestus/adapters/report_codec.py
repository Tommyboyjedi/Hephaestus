import json
from dataclasses import asdict, replace

from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.json_record import JsonRecord
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_case import TestCase
from hephaestus.data_classes.reports.test_logic import TestLogic
from hephaestus.data_classes.reports.trace_correction import TraceCorrection
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.verification.payload_parser_port import PayloadParserPort


class ReportCodec:
    def __init__(self, parser: PayloadParserPort) -> None:
        self.parser = parser

    def decode(self, text: str) -> RoleResponse:
        try:
            raw = json.loads(text)
            if not isinstance(raw, dict):
                raise EngineeringError("PI returned a nonobject")
            keys = frozenset(raw)
            if keys == {"context_request"}:
                return self._context_request(text)
            if keys == {"behaviours", "constraint_refs"}:
                return self._specification(text)
            if keys == {"tests"}:
                return TestLogic(tuple(TestCase(*item) for item in
                    self._records(raw["tests"], ("description", "body"))))
            if keys == {"trace_additions"}:
                return TraceCorrection(tuple(BehaviourTrace(*item) for item in self._records(raw["trace_additions"], ("id", "evidence"))))
            keys = keys - {"trace"}
            decoders = {
                frozenset(("design", "contracts", "source_paths", "invariants", "acceptance")):
                    "plan",
                frozenset(("design", "contracts", "source_paths", "invariants", "acceptance",
                           "architecture_manifest")): "plan",
                frozenset(("design", "contracts", "source_paths", "invariants", "acceptance", "steps")): "plan",
                frozenset(("design", "contracts", "source_paths", "invariants", "acceptance",
                           "architecture_manifest", "steps")): "plan",
                frozenset(("owner", "reason", "evidence", "recommendation")): "diagnosis",
                frozenset(("summary", "files")): "proposal",
                frozenset(("rationale", "files")): "proposal",
                frozenset(("verdict", "findings", "evidence")): "test",
                frozenset(("verdict", "findings", "solid", "polymorphism", "test_adequacy",
                           "engineering_compliant", "evidence")): "review",
                frozenset(("verdict", "findings", "solid", "polymorphism", "test_adequacy",
                           "engineering_compliant", "evidence", "claims")): "review",
                frozenset(("advice", "requires_operator")): "advice",
                frozenset(("escalation",)): "escalation",
                frozenset(("blocked",)): "escalation",
            }
            # Only the controller may resolve an omitted design scope.
            if "design" in keys and "source_paths" not in keys:
                keys = keys | {"source_paths"}
            if keys not in decoders:
                raise EngineeringError("Invalid role report schema")
            response = self.parser.parse(JsonRecord(text), decoders[keys])
            if isinstance(response, Review) and "claims" in raw:
                response = replace(response, claims=self._claims(text))
            if "trace" in raw:
                if not isinstance(response, (ArchitectPlan, FileProposal, Review, TestAssessment)):
                    raise EngineeringError("Trace not permitted in this report")
                response = replace(response, trace=tuple(BehaviourTrace(*item) for item in
                    self._records(raw["trace"], ("id", "evidence"))))
            return response
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            raise EngineeringError("PI did not return strict JSON or valid report schema") from error

    def encode(self, response: RoleResponse) -> str:
        return json.dumps(asdict(response), ensure_ascii=False)

    def _context_request(self, text: str) -> ContextRequest:
        raw = json.loads(text)["context_request"]
        if not isinstance(raw, dict):
            raise EngineeringError("Invalid context request")
        if set(raw) == {"search"} and isinstance(raw["search"], str) and raw["search"].strip():
            return ContextRequest(search=raw["search"])
        if (set(raw) == {"path", "offset"} and isinstance(raw["path"], str)
                and raw["path"] and type(raw["offset"]) is int and raw["offset"] >= 0):
            return ContextRequest(path=raw["path"], offset=raw["offset"])
        raise EngineeringError("Invalid context request: use search or exact path and integer offset")

    def _claims(self, text: str) -> tuple[ReviewClaim, ...]:
        items = self._records(json.loads(text)["claims"],
                              ("finding", "criterion", "kind", "subject", "path", "locator"))
        return tuple(ReviewClaim(a, b, ClaimKind(c), d, e, f) for a, b, c, d, e, f in items)

    def _specification(self, text: str) -> BehaviourSpecification:
        raw = json.loads(text)
        fields = ("id", "given", "when", "then")
        items = raw["behaviours"]
        if not isinstance(items, list):
            raise EngineeringError("Invalid specification behaviours")
        behaviours = []
        for item in items:
            if (not isinstance(item, dict) or set(item) != {*fields, "request_refs"}
                    or not all(isinstance(item[key], str) and item[key].strip() for key in fields)):
                raise EngineeringError("Invalid structured behaviour record")
            behaviours.append(Behaviour(item["id"], item["given"], item["when"], item["then"],
                                        self._refs(item["request_refs"])))
        return BehaviourSpecification(tuple(behaviours), self._refs(raw["constraint_refs"]))

    def _refs(self, items: object) -> tuple[str, ...]:
        if not isinstance(items, list) or not all(isinstance(item, str) and item.strip() for item in items):
            raise EngineeringError("Invalid request reference array")
        return tuple(items)

    def _records(self, items: object, fields: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
        if not isinstance(items, list) or any(
                not isinstance(item, dict) or set(item) != set(fields)
                or not all(isinstance(value, str) and value.strip() for value in item.values())
                for item in items):
            raise EngineeringError("Invalid structured evidence record")
        return tuple(tuple(item[field] for field in fields) for item in items)
