from pathlib import Path
from typing import Protocol


class RedEvidencePort(Protocol):
    def inspect(self, report: Path, paths: tuple[str, ...]) -> tuple[str, ...]: ...
    def inspect_focused(self, report: Path, selection: tuple[tuple[str, ...], bool, int | None]) -> tuple[str, ...]: ...
