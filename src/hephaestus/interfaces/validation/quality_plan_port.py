from pathlib import Path
from typing import Protocol


class QualityPlanPort(Protocol):
    def commands(self, root: Path) -> tuple[tuple[str, ...], ...]: ...
