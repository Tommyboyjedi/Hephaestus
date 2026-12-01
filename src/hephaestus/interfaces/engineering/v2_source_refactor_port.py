from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep


class V2SourceRefactorPort(Protocol):
    def repair(self, context: V2LeafContext, issues: tuple[str, ...]) -> V2LeafStep: ...
