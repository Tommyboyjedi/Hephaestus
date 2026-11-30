from dataclasses import dataclass

from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class TestPreparationServices:
    checkpoints: CheckpointPort
    standards: StandardsPort
