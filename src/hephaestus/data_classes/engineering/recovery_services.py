from dataclasses import dataclass

from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class RecoveryServices:
    authority: RoleAuthorityPort
    reports: RoleReportsPort
    repository: RepositoryPort
    registry: RegistryUpdatePort
    standards: StandardsPort
    checkpoints: CheckpointPort
