import shutil
from pathlib import Path

from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class CheckpointStore:
    def __init__(self, inventory: InventoryPort) -> None:
        self.inventory = inventory

    def capture(self, root: Path, destination: Path) -> Checkpoint:
        manifest = self.inventory.scan(root)
        shutil.copytree(root, destination)
        if self.inventory.scan(destination) != manifest or self.inventory.scan(root) != manifest:
            raise EngineeringError("Checkpoint capture did not preserve the candidate manifest")
        return Checkpoint(destination, manifest)

    def restore(self, root: Path, checkpoint: Checkpoint) -> None:
        if self.inventory.scan(checkpoint.path) != checkpoint.manifest:
            raise EngineeringError("Checkpoint manifest mismatch; restoration prohibited")
        staging = root.with_name(root.name + "-restore")
        if staging.exists():
            raise EngineeringError("Restore staging path already exists")
        try:
            shutil.copytree(checkpoint.path, staging)
            if self.inventory.scan(staging) != checkpoint.manifest:
                raise EngineeringError("Staged checkpoint manifest mismatch")
            shutil.rmtree(root)
            staging.rename(root)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
