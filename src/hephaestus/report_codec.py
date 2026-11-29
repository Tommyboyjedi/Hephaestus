"""JSON adapter. Mapping construction and inspection stay inside this class."""

import json
from dataclasses import asdict, dataclass
from typing import Protocol

from .domain import Contract, EngineeringError
from .reports import (
    Advice, ArchitectPlan, Escalation, EvidenceItem, FileChange, FileProposal,
    Review, RoleResponse, SolidAssessment, TestAssessment,
)


@dataclass(frozen=True)
class JsonRecord:
    """A wire-format value, never a domain dictionary."""

    text: str


class PayloadParserPort(Protocol):
    def plan(self, record: JsonRecord) -> ArchitectPlan: ...
    def proposal(self, record: JsonRecord) -> FileProposal: ...
    def test(self, record: JsonRecord) -> TestAssessment: ...
    def review(self, record: JsonRecord) -> Review: ...
    def advice(self, record: JsonRecord) -> Advice: ...
    def escalation(self, record: JsonRecord) -> Escalation: ...


class PayloadParser:
    def plan(self, record: JsonRecord) -> ArchitectPlan:
        raw = json.loads(record.text)
        if not isinstance(raw["contracts"], list):
            raise EngineeringError("Architect must supply a contracts array")
        contracts = []
        for item in raw["contracts"]:
            if not isinstance(item, dict) or set(item) != set(Contract.__dataclass_fields__) or not all(
                    isinstance(value, str) and value for value in item.values()):
                raise EngineeringError("Invalid architectural contract")
            contracts.append(Contract(**item))
        if len({(item.implementation_file, item.implementation) for item in contracts}) != len(contracts):
            raise EngineeringError("Duplicate implementation contract")
        return ArchitectPlan(self._text(raw["design"]), tuple(contracts),
                             self._texts(raw["source_paths"]), self._texts(raw["invariants"]),
                             self._texts(raw["acceptance"]))

    def proposal(self, record: JsonRecord) -> FileProposal:
        raw = json.loads(record.text)
        key = "summary" if "summary" in raw else "rationale"
        if not isinstance(raw["files"], list):
            raise EngineeringError("Invalid file replacements")
        files = []
        for item in raw["files"]:
            if not isinstance(item, dict) or set(item) != {"path", "content"}:
                raise EngineeringError("Invalid file replacement")
            if not isinstance(item["path"], str) or not isinstance(item["content"], str):
                raise EngineeringError("Path and content must be strings")
            files.append(FileChange(item["path"], item["content"]))
        return FileProposal(self._text(raw[key]), tuple(files), key)

    def test(self, record: JsonRecord) -> TestAssessment:
        raw = json.loads(record.text)
        return TestAssessment(self._text(raw["verdict"]), self._texts(raw["findings"]),
                              self._text(raw["evidence"]))

    def review(self, record: JsonRecord) -> Review:
        raw = json.loads(record.text)
        solid = raw["solid"]
        if not isinstance(solid, dict) or set(solid) != set("SOLID"):
            raise EngineeringError("Invalid SOLID assessment")
        if not isinstance(raw["evidence"], dict):
            raise EngineeringError("Invalid review evidence")
        return Review(self._text(raw["verdict"]), self._texts(raw["findings"]),
                      SolidAssessment(*(self._boolean(solid[key]) for key in "SOLID")),
                      self._boolean(raw["polymorphism"]), self._boolean(raw["test_adequacy"]),
                      self._boolean(raw["engineering_compliant"]),
                      tuple(EvidenceItem(key, self._text(value))
                            for key, value in raw["evidence"].items()))

    def advice(self, record: JsonRecord) -> Advice:
        raw = json.loads(record.text)
        return Advice(self._text(raw["advice"]), self._boolean(raw["requires_operator"]))

    def escalation(self, record: JsonRecord) -> Escalation:
        raw = json.loads(record.text)
        if "blocked" in raw:
            return Escalation("operator", self._text(raw["blocked"]), True)
        if not isinstance(raw["escalation"], dict) or set(raw["escalation"]) != {"target", "reason"}:
            raise EngineeringError("Invalid escalation schema")
        return Escalation(self._text(raw["escalation"]["target"]),
                          self._text(raw["escalation"]["reason"]))

    def _text(self, value: object) -> str:
        if not isinstance(value, str) or not value.strip():
            raise EngineeringError("Expected nonempty text")
        return value

    def _texts(self, value: object) -> tuple[str, ...]:
        if not isinstance(value, list):
            raise EngineeringError("Expected text array")
        return tuple(self._text(item) for item in value)

    def _boolean(self, value: object) -> bool:
        if type(value) is not bool:
            raise EngineeringError("Expected boolean")
        return value


class ReportCodec:
    def __init__(self, parser: PayloadParserPort) -> None:
        self.parser = parser

    def decode(self, text: str) -> RoleResponse:
        try:
            raw = json.loads(text)
            if not isinstance(raw, dict):
                raise EngineeringError("PI returned a nonobject")
            keys = frozenset(raw)
            decoders = {
                frozenset(("design", "contracts", "source_paths", "invariants", "acceptance")):
                    self.parser.plan,
                frozenset(("summary", "files")): self.parser.proposal,
                frozenset(("rationale", "files")): self.parser.proposal,
                frozenset(("verdict", "findings", "evidence")): self.parser.test,
                frozenset(("verdict", "findings", "solid", "polymorphism", "test_adequacy",
                           "engineering_compliant", "evidence")): self.parser.review,
                frozenset(("advice", "requires_operator")): self.parser.advice,
                frozenset(("escalation",)): self.parser.escalation,
                frozenset(("blocked",)): self.parser.escalation,
            }
            if keys not in decoders:
                raise EngineeringError("Invalid role report schema")
            return decoders[keys](JsonRecord(text))
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            raise EngineeringError("PI did not return strict JSON or valid report schema") from error

    def encode(self, response: RoleResponse) -> str:
        return json.dumps(asdict(response), ensure_ascii=False)
