import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.data_classes.engineering.v2_specification_review import V2SpecificationReview
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.engineering.v2_specification_builder_port import (
    V2SpecificationBuilderPort,
)


class V2Specificator:
    def __init__(self, reasoning: V2ReasoningPort, builder: V2SpecificationBuilderPort) -> None:
        self.reasoning = reasoning
        self.builder = builder

    def specify(self, request: V2SpecificationRequest) -> V2Specification:
        spans = self.builder.spans(request.task)
        catalog = json.dumps([asdict(span) for span in spans])
        request.journal.record("v2-requirement-catalog", catalog)
        facts = (("original_task", request.task), ("requirement_spans", catalog))
        specification = self._ground(request, V2Commission(V2ReasoningKind.SPECIFICATION, None, facts))
        review = self.reasoning.decide(V2Commission(V2ReasoningKind.SPECIFICATION_REVIEW, None,
            (*facts, ("grounded_specification", json.dumps(asdict(specification))))))
        if not isinstance(review, V2SpecificationReview):
            raise EngineeringError("V2 specification Reviewer returned foreign decision")
        request.journal.record("v2-specification-review", json.dumps(asdict(review)))
        if not (review.complete and review.faithful and review.minimal):
            raise EngineeringError("V2 specification veto: " + review.reason)
        request.journal.record("v2-frozen-specification", json.dumps(asdict(specification)))
        return specification

    def _ground(self, request: V2SpecificationRequest, commission: V2Commission) -> V2Specification:
        budget = request.limits.report_corrections
        if budget < 0:
            raise EngineeringError("V2 specification correction budget must be nonnegative")
        current, corrections = commission, 0
        while True:
            decision = self.reasoning.decide(current)
            if not isinstance(decision, V2SpecificationDecision):
                raise EngineeringError("V2 Specificator returned foreign decision")
            try:
                return self.builder.build(request.task, decision)
            except EngineeringError as error:
                exhausted = corrections >= budget
                request.journal.record("v2-specification-rejected", json.dumps({
                    "corrections": corrections, "budget": budget, "exhausted": exhausted,
                    "diagnostic": str(error)}))
                if exhausted:
                    raise
                corrections += 1
                current = replace(commission, correction="Specification contract rejection: " + str(error))
