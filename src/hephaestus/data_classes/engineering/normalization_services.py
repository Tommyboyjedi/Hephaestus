from dataclasses import dataclass

from hephaestus.interfaces.engineering.repository_intake_port import RepositoryIntakePort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class NormalizationServices:
    compliance: RepositoryCompliancePort
    repository: RepositoryPort
    reports: RoleReportsPort
    standards: StandardsPort
    registry: RegistryUpdatePort
    quality: QualityPlanPort
    intake: RepositoryIntakePort
    authority: RoleAuthorityPort
    checkpoints: CheckpointPort
