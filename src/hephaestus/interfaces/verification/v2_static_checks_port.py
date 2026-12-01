from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest


class V2StaticChecksPort(Protocol):
    def inspect(self, request: V2LeafRequest, test_only: bool) -> tuple[str, ...]: ...
