import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.verification.v2_verification_view_request import (
    V2VerificationViewRequest,
)
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class VerificationView:
    def __init__(self, inventory: InventoryPort, jobs_root: Path | None = None) -> None:
        self.inventory = inventory
        self.jobs_root = jobs_root

    @contextmanager
    def open(self, request: V2VerificationViewRequest) -> Iterator[Path]:
        source, journal = request.source, request.journal
        if (not source.is_dir() or not journal.is_dir()
                or source.resolve() != source or journal.resolve() != journal
                or journal.is_relative_to(source)
                or (source.is_relative_to(journal) and not self._staged_source(source, journal))
                or request.purpose not in ("quality", "verification", "static", "imports")
                or self.inventory.scan(source) != request.expected):
            raise EngineeringError("V2 verification requires canonical disjoint pinned inputs")
        parent = self.jobs_root if self.jobs_root is not None else journal
        if self.jobs_root is not None:
            self._validate_jobs_root(parent, (source, journal))
        name = "verification-view" if self.jobs_root is not None else "candidate"
        with TemporaryDirectory(prefix="v2-" + request.purpose + "-", dir=parent) as directory:
            target = Path(directory) / name
            shutil.copytree(source, target)
            if self.inventory.scan(target) != request.expected:
                raise EngineeringError("V2 verification view differs from canonical candidate")
            try:
                yield target
            finally:
                if self.inventory.scan(source) != request.expected:
                    raise EngineeringError("V2 verification changed canonical candidate")

    def _staged_source(self, source: Path, journal: Path) -> bool:
        # Controller-owned normalization/refactoring previews are pinned inputs, not evidence roots.
        return (source.name == "candidate" and source.parent.parent == journal
                and source.parent.name.startswith(("v2-refactor-", "v2-normalize-")))

    def _validate_jobs_root(self, root: Path, protected: tuple[Path, ...]) -> None:
        if (not root.is_absolute() or not root.is_dir() or root.resolve() != root or root.name != "jobs"
                or any(root.is_relative_to(path) or path.is_relative_to(root) for path in protected)):
            raise EngineeringError("V2 isolated verification requires an external canonical jobs root")
