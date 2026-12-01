from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2SymbolRequest:
    root: Path
    policy: Policy
    declarations: tuple[V2SymbolDeclaration, ...]
    approved_source_paths: tuple[str, ...]
    import_root: str
    source_manifest: Manifest
