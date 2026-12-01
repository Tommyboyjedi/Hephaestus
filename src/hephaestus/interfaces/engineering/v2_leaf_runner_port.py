from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult


class V2LeafRunnerPort(Protocol):
    def run(self, request: V2LeafRequest) -> V2LeafResult: ...
