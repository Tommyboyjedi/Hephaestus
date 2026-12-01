import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_oracle_decision import V2OracleDecision
from hephaestus.data_classes.engineering.v2_test_decision import V2TestDecision
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2ReasoningCodec:
    def test_decoded_reasoning_drives_actual_compilers(self, tmp_path: Path) -> None:
        composition = Composition()
        request = V2CompilerFixture().request(tmp_path)
        symbols = request.symbols
        choice = composition.decode_v2_reasoning(V2WireReply(V2ReasoningKind.DESIGN,
            '{"existing_implementation":"services.upper_formatter.UpperFormatter","class_name":"LowerFormatter"}'))
        assert isinstance(choice, V2BindingChoice)
        design = composition.compile_v2_design(V2DesignRequest(
            symbols.root, symbols.policy, request.baseline, "src/demo",
            symbols.approved_source_paths, symbols.approved_source_paths[0], choice))
        catalog = composition.v2_symbols(symbols)
        lower = next(symbol.id for symbol in catalog if symbol.prospective)
        reply = json.dumps({"scenarios": [
            {"mode": "call", "description": "unicode", "symbol_id": lower,
             "method": "format", "arguments": ["ÜBER"], "expected": "über", "constructor": []},
            {"mode": "logic", "description": "empty", "symbols": [lower],
             "body": "assert LowerFormatter().format('') == ''"},
        ]})
        decision = composition.decode_v2_reasoning(V2WireReply(V2ReasoningKind.TESTS, reply))
        assert isinstance(decision, V2TestDecision)
        rendered = composition.compile_v2_tests(replace(request, scenarios=decision.scenarios))
        assert rendered.file.content is not None
        assert "assert LowerFormatter().format('ÜBER') == 'über'" in rendered.file.content
        implementation = composition.decode_v2_reasoning(V2WireReply(V2ReasoningKind.IMPLEMENTATION,
            '{"methods":[{"method":"format","body":"return value.lower()"}]}'))
        assert isinstance(implementation, V2ImplementationDecision)
        compiled = composition.compile_v2_implementation(V2ImplementationRequest(design, implementation.methods))
        assert compiled.content is not None and "return value.lower()" in compiled.content

    @pytest.mark.parametrize("passed", [True, False])
    def test_oracle_response_is_typed_semantic_decision_only(self, passed: bool) -> None:
        reply = json.dumps({"correct_expectations": passed, "relevant_to_behaviour": True,
                            "can_execute_after_implementation": True, "reason": "test_bh_001"})
        decision = Composition().decode_v2_reasoning(V2WireReply(V2ReasoningKind.ORACLE, reply))
        assert decision == V2OracleDecision(passed, True, True, "test_bh_001")

    @pytest.mark.parametrize(("kind", "text"), [
        (V2ReasoningKind.DESIGN, ""),
        (V2ReasoningKind.DESIGN, "{"),
        (V2ReasoningKind.DESIGN, "[]"),
        (V2ReasoningKind.DESIGN, '{"existing_implementation":"x","class_name":"Y","path":"p"}'),
        (V2ReasoningKind.DESIGN, '{"existing_implementation":"x","class_name":"Y","class_name":"Z"}'),
        (V2ReasoningKind.DESIGN, '{"existing_implementation":"x","class_name":null}'),
        (V2ReasoningKind.DESIGN, '{"existing_implementation":"x","class_name":" "}'),
        (V2ReasoningKind.TESTS, '{"scenarios":[]}'),
        (V2ReasoningKind.TESTS, '{"scenarios":[[]]}'),
        (V2ReasoningKind.TESTS, '{"scenarios":[{"mode":"unknown"}]}'),
        (V2ReasoningKind.TESTS, ('{"scenarios":[{"mode":"call","description":"x","symbol_id":"s",'
                                '"method":"m","arguments":[],"expected":NaN,"constructor":[]}]}')),
        (V2ReasoningKind.TESTS, ('{"scenarios":[{"mode":"call","description":"x","symbol_id":"s",'
                                '"method":"m","arguments":[],"expected":[],"constructor":[]}]}')),
        (V2ReasoningKind.IMPLEMENTATION, '{"methods":[]}'),
        (V2ReasoningKind.IMPLEMENTATION, ('{"methods":[{"method":"m","body":"return 1"},'
                                         '{"method":"m","body":"return 2"}]}')),
        (V2ReasoningKind.IMPLEMENTATION, '{"methods":[{"method":"m","body":"return 1","path":"p"}]}'),
        (V2ReasoningKind.ORACLE, '{"verdict":"pass","findings":[],"evidence":"x"}'),
        (V2ReasoningKind.ORACLE, ('{"correct_expectations":"true","relevant_to_behaviour":true,'
                                 '"can_execute_after_implementation":true,"reason":"x"}')),
        (V2ReasoningKind.ORACLE, ('{"correct_expectations":true,"relevant_to_behaviour":true,'
                                 '"can_execute_after_implementation":true,"reason":""}')),
        (V2ReasoningKind.ORACLE, ('{"correct_expectations":true,"relevant_to_behaviour":true,'
                                 '"can_execute_after_implementation":true,"reason":"x","verdict":"pass"}')),
    ])
    def test_invalid_or_cross_role_json_is_rejected(self, kind: V2ReasoningKind, text: str) -> None:
        with pytest.raises(EngineeringError):
            Composition().decode_v2_reasoning(V2WireReply(kind, text))
