from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult


class V2LeafFactoryPort(Protocol):
    def run(self, request: V2LeafRequest, inputs: V2LeafInputs) -> V2LeafResult: ...
