from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PreparedRepository:
    baseline: Path
    candidate: Path
    revision: str
