from dataclasses import dataclass

from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.reports.file_change import FileChange


@dataclass(frozen=True)
class V2DesignArtifacts:
    registry: Registry
    registry_change: FileChange
    symbol: V2SymbolDeclaration
    deferred_scaffold: FileChange
    composition_files: tuple[FileChange, ...] = ()
    existing_source: bool = False
