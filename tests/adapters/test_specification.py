import json

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.data_classes.reports.trace_correction import TraceCorrection
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.prompt_renderer import PromptRenderer


class TestSpecification:
    def test_wire_specification_and_trace(self) -> None:
        codec = ReportCodec(PayloadParser())
        raw = {"behaviours": [{"id": "BH-001", "given": "input", "when": "format",
                               "then": "lowercase", "request_refs": ["REQ-001", "REQ-002"]}], "constraint_refs": []}
        assert codec.decode(json.dumps(raw)) == BehaviourSpecification((
            Behaviour("BH-001", "input", "format", "lowercase", ("REQ-001", "REQ-002")),), ())
        assert codec.decode(json.dumps({"verdict": "pass", "findings": [], "evidence": "test",
            "trace": [{"id": "BH-001", "evidence": "test_lowercase"}]})) == FunctionalAssessment(
                "pass", (), "test", (BehaviourTrace("BH-001", "test_lowercase"),))

    @pytest.mark.parametrize("raw", [
        {"behaviours": {}, "constraint_refs": []},
        {"behaviours": [], "constraint_refs": [3]},
        {"behaviours": [{"id": "BH-001"}], "constraint_refs": []},
        {"behaviours": [{"id": "BH-001", "given": "input", "when": "format",
                         "then": "lowercase", "request_refs": "REQ-001"}], "constraint_refs": []},
        {"behaviours": [{"id": "BH-001", "given": "input", "when": "format",
                         "then": "lowercase", "request_refs": [1]}], "constraint_refs": []},
        {"behaviours": [{"id": "BH-001", "given": "input", "when": "format",
                         "then": "lowercase", "request_excerpt": "lowercase"}], "constraints": []},
        {"behaviours": [], "constraint_refs": [], "files": []},
        {"blocked": "stop", "trace": []},
        {"verdict": "pass", "findings": [], "evidence": "test", "trace": [{"id": "BH-001"}]},
        {"verdict": "pass", "findings": [], "evidence": "test", "trace": [{"id": "BH-001", "evidence": ""}]},
    ])
    def test_strict_wire_contract(self, raw: object) -> None:
        with pytest.raises(EngineeringError):
            ReportCodec(PayloadParser()).decode(json.dumps(raw))

    def test_trace_correction_wire_contract(self) -> None:
        raw = {"trace_additions": [{"id": "BH-011", "evidence": "registered binding"}]}
        assert ReportCodec(PayloadParser()).decode(json.dumps(raw)) == TraceCorrection((
            BehaviourTrace("BH-011", "registered binding"),))

    @pytest.mark.parametrize("raw", [
        {"trace_additions": [{"id": "BH-011"}]},
        {"trace_additions": [{"id": "BH-011", "evidence": ""}]},
        {"trace_additions": [{"id": "BH-011", "evidence": "binding"}], "files": []},
        {"trace_additions": {"id": "BH-011", "evidence": "binding"}},
    ])
    def test_invalid_trace_correction_wire_contract(self, raw: object) -> None:
        with pytest.raises(EngineeringError):
            ReportCodec(PayloadParser()).decode(json.dumps(raw))

    def test_specificator_prompt_is_behavioural_not_engineering(self) -> None:
        prompt = PromptRenderer(PromptText()).system_prompt(Role.SPECIFICATOR, "specification")
        assert "business-behaviour analyst" in prompt
        assert "BH-001" in prompt
        assert "SOLID" not in prompt and "Ruff" not in prompt
