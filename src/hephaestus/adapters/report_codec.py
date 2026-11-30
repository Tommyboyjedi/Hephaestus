import json
from dataclasses import asdict, replace

from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.reports.json_record import JsonRecord
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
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
                return replace(response, claims=self._claims(text))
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
        items = json.loads(text)["claims"]
        fields = set(ReviewClaim.__dataclass_fields__)
        if not isinstance(items, list) or any(
                not isinstance(item, dict) or set(item) != fields
                or not all(isinstance(value, str) and value.strip() for value in item.values())
                for item in items):
            raise EngineeringError("Invalid review claim schema")
        return tuple(ReviewClaim(item["finding"], item["criterion"], ClaimKind(item["kind"]),
                                 item["subject"], item["path"], item["excerpt"]) for item in items)
