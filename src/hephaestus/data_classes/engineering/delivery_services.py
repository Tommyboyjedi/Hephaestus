from dataclasses import dataclass

from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class DeliveryServices:
    standards: StandardsPort
    compliance: RepositoryCompliancePort
    repository: RepositoryPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    quality: QualityPlanPort
