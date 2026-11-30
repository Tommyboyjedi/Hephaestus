from dataclasses import dataclass

from hephaestus.interfaces.engineering.artifact_recovery_port import ArtifactRecoveryPort
from hephaestus.interfaces.engineering.functional_preparation_port import FunctionalPreparationPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class FocusedPreparationServices:
    authority: RoleAuthorityPort
    registry: RegistryUpdatePort
    standards: StandardsPort
    checkpoints: CheckpointPort
    tests: FunctionalPreparationPort
    recovery: ArtifactRecoveryPort
