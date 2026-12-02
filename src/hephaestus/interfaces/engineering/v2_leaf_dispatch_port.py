from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.verification.v2_test_run import V2TestRun


class V2LeafDispatchPort(Protocol):
    def baseline(self, request: V2LeafRequest) -> V2TestRun: ...
    def execute(self, context: V2LeafContext) -> V2LeafStep: ...
