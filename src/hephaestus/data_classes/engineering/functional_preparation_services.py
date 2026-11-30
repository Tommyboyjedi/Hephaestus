from dataclasses import dataclass

from hephaestus.interfaces.engineering.artifact_recovery_port import ArtifactRecoveryPort
from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.functional_tests_port import FunctionalTestsPort
from hephaestus.interfaces.engineering.refactor_port import RefactorPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort


@dataclass(frozen=True)
class FunctionalPreparationServices:
    focused_tests: FocusedTestsPort
    functional: FunctionalTestsPort
    refactor: RefactorPort
    checkpoints: CheckpointPort
    recovery: ArtifactRecoveryPort
