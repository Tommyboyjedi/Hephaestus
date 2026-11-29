from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.architecture.contract import Contract


@dataclass(frozen=True)
class StandardsRequest:
    baseline: Path
    candidate: Path
    changed: tuple[str, ...]
    contracts: tuple[Contract, ...]
    exceptions: tuple[str, ...]
    planned_source_paths: tuple[str, ...] = ()
