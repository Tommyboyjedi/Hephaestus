from typing import Protocol

from hephaestus.data_classes.engineering.v2_requirement_span import V2RequirementSpan
from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision


class V2SpecificationBuilderPort(Protocol):
    def spans(self, task: str) -> tuple[V2RequirementSpan, ...]: ...
    def build(self, task: str, decision: V2SpecificationDecision) -> V2Specification: ...
