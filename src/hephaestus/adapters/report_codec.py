import json
from dataclasses import asdict

from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.data_classes.reports.json_record import JsonRecord
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.source_citation import SourceCitation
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
            if keys == {"assessment", "reason", "citations"}:
                return self._intake_challenge(text)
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
                frozenset(("advice", "requires_operator")): "advice",
                frozenset(("escalation",)): "escalation",
                frozenset(("blocked",)): "escalation",
            }
            if keys not in decoders:
                raise EngineeringError("Invalid role report schema")
            return self.parser.parse(JsonRecord(text), decoders[keys])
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

    def _intake_challenge(self, text: str) -> IntakeChallenge:
        raw = json.loads(text)
        if not isinstance(raw["assessment"], str) or not isinstance(raw["reason"], str):
            raise EngineeringError("Invalid intake challenge assessment")
        items = raw["citations"]
        if not isinstance(items, list) or not items or any(
                not isinstance(item, dict) or set(item) != {"path", "excerpt"}
                or not all(isinstance(value, str) and value.strip() for value in item.values())
                for item in items):
            raise EngineeringError("Invalid intake challenge citations")
        return IntakeChallenge(raw["assessment"], raw["reason"],
                               tuple(SourceCitation(item["path"], item["excerpt"]) for item in items))
