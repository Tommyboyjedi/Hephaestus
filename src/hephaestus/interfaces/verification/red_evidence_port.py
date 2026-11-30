from pathlib import Path
from typing import Protocol


class RedEvidencePort(Protocol):
    def inspect(self, report: Path, paths: tuple[str, ...]) -> tuple[str, ...]: ...
