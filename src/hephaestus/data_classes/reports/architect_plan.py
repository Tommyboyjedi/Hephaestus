from dataclasses import dataclass

from hephaestus.data_classes.architecture.contract import Contract


@dataclass(frozen=True)
class ArchitectPlan:
    design: str
    contracts: tuple[Contract, ...]
    source_paths: tuple[str, ...]
    invariants: tuple[str, ...]
    acceptance: tuple[str, ...]
    architecture_manifest: str = ""
