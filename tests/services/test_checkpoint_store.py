from pathlib import Path

import pytest

from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.file_inventory import FileInventory


class TestCheckpointStore:
    @pytest.mark.parametrize("corrupted", [False, True])
    def test_restore_checks_manifest_before_touching_candidate(self, tmp_path: Path, corrupted: bool) -> None:
        root = tmp_path / "candidate"
        root.mkdir()
        (root / "value.py").write_text("baseline")
        store = CheckpointStore(FileInventory())
        checkpoint = store.capture(root, tmp_path / "checkpoint")
        (root / "value.py").write_text("candidate")
        if corrupted:
            (checkpoint.path / "value.py").write_text("tampered")
            with pytest.raises(EngineeringError, match="manifest mismatch"):
                store.restore(root, checkpoint)
            assert (root / "value.py").read_text() == "candidate"
        else:
            store.restore(root, checkpoint)
            assert FileInventory().scan(root) == checkpoint.manifest
            assert (root / "value.py").read_text() == "baseline"
