from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.reports.file_change import FileChange


@dataclass(frozen=True)
class V2RenderedTests:
    file: FileChange
    selectors: tuple[str, ...]
    catalog: tuple[V2Symbol, ...]
