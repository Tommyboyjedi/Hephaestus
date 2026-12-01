from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_test_repair_request import V2TestRepairRequest


class V2TestRepairCompilerPort(Protocol):
    def compile(self, request: V2TestRepairRequest) -> V2LeafContext: ...
