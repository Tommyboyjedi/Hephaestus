from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic


@dataclass(frozen=True)
class V2TestRepairRequest:
    context: V2LeafContext
    logic: V2MethodLogic
