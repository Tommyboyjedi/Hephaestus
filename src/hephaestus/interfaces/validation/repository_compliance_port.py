from pathlib import Path
from typing import Protocol


class RepositoryCompliancePort(Protocol):
    def inspect(self, root: Path) -> tuple[str, ...]: ...
