from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2VerificationViewRequest:
    source: Path
    journal: Path
    expected: Manifest
    purpose: str
