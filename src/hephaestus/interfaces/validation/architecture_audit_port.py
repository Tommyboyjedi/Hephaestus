from pathlib import Path
from typing import Protocol


class ArchitectureAuditPort(Protocol):
    def audit(self, root: Path) -> tuple[str, ...]: ...
