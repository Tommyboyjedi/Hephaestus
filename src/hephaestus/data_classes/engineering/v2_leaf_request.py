from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.engineering.v2_subdivision_seed import V2SubdivisionSeed
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2LeafRequest:
    """One already-approved leaf in an operator-provided disposable candidate."""

    root: Path
    journal: JournalPort
    policy: Policy
    baseline: Manifest
    behaviour: Behaviour
    package_root: str
    import_root: str
    source_path: str
    test_path: str
    existing_symbols: tuple[V2SymbolDeclaration, ...]
    require_find_spec: bool = True
    related_behaviours: tuple[Behaviour, ...] = ()
    campaign_context: str = ""
    recovery_seed: V2SubdivisionSeed | None = None
