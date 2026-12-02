from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.engineering.v2_normalization_approval import V2NormalizationApproval
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2CampaignRequest:
    root: Path
    journal: JournalPort
    policy: Policy
    baseline: Manifest
    task: str
    package_root: str
    import_root: str
    targets: tuple[V2WorkTarget, ...]
    assignments: tuple[V2WorkAssignment, ...]
    existing_symbols: tuple[V2SymbolDeclaration, ...]
    require_find_spec: bool = True
    normalization_approval: V2NormalizationApproval | None = None
    all_behaviours_to_single_target: bool = False
