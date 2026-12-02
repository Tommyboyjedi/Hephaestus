from typing import Protocol

from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest


class V2SpecificatorPort(Protocol):
    def specify(self, request: V2SpecificationRequest) -> V2Specification: ...
