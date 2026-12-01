from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep


class V2LeafArtifactStagesPort(Protocol):
    def design(self, context: V2LeafContext) -> V2LeafStep: ...
    def tests(self, context: V2LeafContext) -> V2LeafStep: ...
    def implementation(self, context: V2LeafContext) -> V2LeafStep: ...
