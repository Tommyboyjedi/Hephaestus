from typing import Protocol

from hephaestus.data_classes.architecture.source_index import SourceIndex


class DuplicationPort(Protocol):
    def inspect(self, source: SourceIndex) -> tuple[str, ...]: ...
