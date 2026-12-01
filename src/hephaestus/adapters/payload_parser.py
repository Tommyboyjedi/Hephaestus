import json
from collections.abc import Callable

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.reports.advice import Advice
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_step import BehaviourStep
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.evidence_item import EvidenceItem
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.json_record import JsonRecord
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.solid_assessment import SolidAssessment
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.exceptions.engineering_error import EngineeringError


class PayloadParser:
    def parse(self, record: JsonRecord, kind: str) -> RoleResponse:
        parsers: dict[str, Callable[[JsonRecord], RoleResponse]] = {"plan": self.plan, "proposal": self.proposal, "test": self.test,
                   "review": self.review, "advice": self.advice, "escalation": self.escalation,
                   "diagnosis": self.diagnosis, "oracle": self.oracle}
        return parsers[kind](record)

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
                             self._texts(raw.get("source_paths", [])), self._texts(raw["invariants"]),
                             self._texts(raw["acceptance"]),
                             self._text(raw["architecture_manifest"]) if "architecture_manifest" in raw else "",
                             self._steps(record), source_paths_omitted="source_paths" not in raw)

    def _steps(self, record: JsonRecord) -> tuple[BehaviourStep, ...]:
        items = json.loads(record.text).get("steps", [])
        if not isinstance(items, list) or any(not isinstance(item, dict)
                or set(item) != {"description", "source_paths", "acceptance"} for item in items):
            raise EngineeringError("Invalid ordered behaviour steps")
        return tuple(BehaviourStep(self._text(item["description"]),
                     self._texts(item["source_paths"]), self._texts(item["acceptance"])) for item in items)

    def diagnosis(self, record: JsonRecord) -> RecoveryDiagnosis:
        raw = json.loads(record.text)
        return RecoveryDiagnosis(self._text(raw["owner"]), self._text(raw["reason"]),
                                 self._texts(raw["evidence"]), self._text(raw["recommendation"]))

    def proposal(self, record: JsonRecord) -> FileProposal:
        raw = json.loads(record.text)
        key = "summary" if "summary" in raw else "rationale"
        if not isinstance(raw["files"], list):
            raise EngineeringError("Invalid file replacements")
        files = []
        for item in raw["files"]:
            if not isinstance(item, dict) or set(item) != {"path", "content"}:
                raise EngineeringError("Invalid file replacement")
            if not isinstance(item["path"], str) or (item["content"] is not None
                    and not isinstance(item["content"], str)):
                raise EngineeringError("Path must be a string; content must be a string or explicit null")
            files.append(FileChange(item["path"], item["content"]))
        return FileProposal(self._text(raw[key]), tuple(files), key)

    def test(self, record: JsonRecord) -> TestAssessment:
        raw = json.loads(record.text)
        return TestAssessment(self._text(raw["verdict"]), self._texts(raw["findings"]), self._text(raw["evidence"]))

    def oracle(self, record: JsonRecord) -> OracleDecision:
        raw = json.loads(record.text)
        return OracleDecision(self._boolean(raw["correct_expectations"]), self._boolean(raw["relevant_to_behaviour"]),
                              self._boolean(raw["can_execute_after_implementation"]), self._text(raw["reason"]))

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
