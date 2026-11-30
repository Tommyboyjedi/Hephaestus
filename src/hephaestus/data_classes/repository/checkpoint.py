from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class Checkpoint:
    path: Path
    manifest: Manifest
