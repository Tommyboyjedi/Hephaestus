from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.repository.checkpoint import Checkpoint


class CheckpointPort(Protocol):
    def capture(self, root: Path, destination: Path) -> Checkpoint: ...
    def restore(self, root: Path, checkpoint: Checkpoint) -> None: ...
