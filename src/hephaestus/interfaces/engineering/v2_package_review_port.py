from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep


class V2PackageReviewPort(Protocol):
    def oracle(self, context: V2LeafContext) -> V2LeafStep: ...
    def final_review(self, context: V2LeafContext) -> V2LeafStep: ...
    def record_tests(self, context: V2LeafContext) -> None: ...
