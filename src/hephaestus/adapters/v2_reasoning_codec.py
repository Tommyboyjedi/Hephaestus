from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_decision import V2CompositionDecision
from hephaestus.data_classes.architecture.v2_composition_intent import V2CompositionIntent
from hephaestus.data_classes.engineering.v2_behaviour_intent import V2BehaviourIntent
from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_final_decision import V2FinalDecision
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic
from hephaestus.data_classes.engineering.v2_oracle_decision import V2OracleDecision
from hephaestus.data_classes.engineering.v2_reasoning_decision import V2ReasoningDecision
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.data_classes.engineering.v2_specification_review import V2SpecificationReview
from hephaestus.data_classes.engineering.v2_subdivision_decision import V2SubdivisionDecision
from hephaestus.data_classes.engineering.v2_test_decision import V2TestDecision
from hephaestus.data_classes.engineering.v2_test_scenario import V2TestScenario
from hephaestus.data_classes.engineering.v2_wire_object import V2WireObject
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_wire_reader_port import V2WireReaderPort


class V2ReasoningCodec:
    def __init__(self, reader: V2WireReaderPort) -> None:
        self.reader = reader

    def decode(self, reply: V2WireReply) -> V2ReasoningDecision:
        value = self.reader.parse(reply.text)
        if reply.kind == V2ReasoningKind.SPECIFICATION:
            return self._specification(value)
        if reply.kind == V2ReasoningKind.SUBDIVISION:
            children, = self.reader.fields(value, ("children",))
            return V2SubdivisionDecision(tuple(self._intent(item) for item in self.reader.array(children)))
        if reply.kind in (V2ReasoningKind.SPECIFICATION_REVIEW, V2ReasoningKind.SUBDIVISION_REVIEW):
            complete, faithful, minimal, reason = self.reader.fields(value, ("complete", "faithful", "minimal", "reason"))
            return V2SpecificationReview(self.reader.boolean(complete), self.reader.boolean(faithful),
                                         self.reader.boolean(minimal), self.reader.text(reason))
        if reply.kind == V2ReasoningKind.COMPOSITION_DESIGN:
            binding, name, port, implementation, methods = self.reader.fields(
                value, ("existing_implementation", "class_name", "protocol_name", "implementation_name", "method_names"))
            return V2CompositionDecision(V2BindingChoice(self.reader.text(binding), self.reader.text(name)),
                V2CompositionIntent(self.reader.text(port), self.reader.text(implementation),
                                    tuple(self.reader.text(item) for item in self.reader.array(methods))))
        if reply.kind == V2ReasoningKind.DESIGN:
            binding, name = self.reader.fields(value, ("existing_implementation", "class_name"))
            return V2BindingChoice(self.reader.text(binding), self.reader.text(name))
        if reply.kind == V2ReasoningKind.TESTS:
            return self._tests(value)
        if reply.kind in (V2ReasoningKind.IMPLEMENTATION, V2ReasoningKind.SOURCE_REFACTOR,
                          V2ReasoningKind.TEST_REFACTOR, V2ReasoningKind.NORMALIZATION_REPAIR):
            return self._implementation(value)
        if reply.kind == V2ReasoningKind.ORACLE:
            return self._oracle(value)
        if reply.kind in (V2ReasoningKind.FINAL_REVIEW, V2ReasoningKind.NORMALIZATION_REVIEW):
            return self._final(value)
        if reply.kind == V2ReasoningKind.CAMPAIGN_REVIEW:
            complete, constraints, integrated, reason = self.reader.fields(
                value, ("requirements_complete", "constraints_preserved", "integration_correct", "reason"))
            return V2CampaignReview(self.reader.boolean(complete), self.reader.boolean(constraints),
                                    self.reader.boolean(integrated), self.reader.text(reason))
        raise EngineeringError("Unknown V2 reasoning commission")

    def _tests(self, value: object) -> V2TestDecision:
        raw, = self.reader.fields(value, ("scenarios",))
        scenarios = tuple(self._scenario(item) for item in self.reader.array(raw))
        if not scenarios:
            raise EngineeringError("V2 Tester must propose at least one scenario")
        return V2TestDecision(scenarios)

    def _scenario(self, value: object) -> V2TestScenario:
        if not isinstance(value, V2WireObject):
            raise EngineeringError("V2 scenario must be an object")
        mode = next((item for key, item in value.pairs if key == "mode"), None)
        if mode == "call":
            _, description, symbol, method, arguments, expected, constructor = self.reader.fields(
                value, ("mode", "description", "symbol_id", "method", "arguments", "expected", "constructor"))
            return V2CallScenario(self.reader.text(description), self.reader.text(symbol), self.reader.text(method),
                                  tuple(self.reader.literal(item) for item in self.reader.array(arguments)),
                                  self.reader.literal(expected),
                                  tuple(self.reader.literal(item) for item in self.reader.array(constructor)))
        if mode == "logic":
            _, description, symbols, body = self.reader.fields(value, ("mode", "description", "symbols", "body"))
            return V2LogicScenario(self.reader.text(description),
                                   tuple(self.reader.text(item) for item in self.reader.array(symbols)),
                                   self.reader.text(body))
        raise EngineeringError("V2 scenario mode must be call or logic")

    def _implementation(self, value: object) -> V2ImplementationDecision:
        raw, = self.reader.fields(value, ("methods",))
        methods = tuple(self._method(item) for item in self.reader.array(raw))
        if not methods or len({item.method for item in methods}) != len(methods):
            raise EngineeringError("V2 Developer requires unique nonempty method bodies")
        return V2ImplementationDecision(methods)

    def _method(self, value: object) -> V2MethodLogic:
        name, body = self.reader.fields(value, ("method", "body"))
        return V2MethodLogic(self.reader.text(name), self.reader.text(body))

    def _oracle(self, value: object) -> V2OracleDecision:
        correct, relevant, executable, reason = self.reader.fields(
            value, ("correct_expectations", "relevant_to_behaviour", "can_execute_after_implementation", "reason"))
        return V2OracleDecision(self.reader.boolean(correct), self.reader.boolean(relevant),
                                self.reader.boolean(executable), self.reader.text(reason))

    def _final(self, value: object) -> V2FinalDecision:
        correct, contracts, adequate, reason = self.reader.fields(
            value, ("correct_behaviour", "preserves_contracts", "tests_adequate", "reason"))
        return V2FinalDecision(self.reader.boolean(correct), self.reader.boolean(contracts),
                               self.reader.boolean(adequate), self.reader.text(reason))

    def _specification(self, value: object) -> V2SpecificationDecision:
        behaviours, constraints, context = self.reader.fields(value, ("behaviours", "constraints", "context"))
        return V2SpecificationDecision(tuple(self._intent(item) for item in self.reader.array(behaviours)),
            tuple(self.reader.text(item) for item in self.reader.array(constraints)),
            tuple(self.reader.text(item) for item in self.reader.array(context)))

    def _intent(self, value: object) -> V2BehaviourIntent:
        given, when, then, requirements = self.reader.fields(value, ("given", "when", "then", "requirements"))
        return V2BehaviourIntent(self.reader.text(given), self.reader.text(when), self.reader.text(then),
                                 tuple(self.reader.text(item) for item in self.reader.array(requirements)))
