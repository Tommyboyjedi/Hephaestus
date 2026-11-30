from dataclasses import dataclass

from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort


@dataclass(frozen=True)
class IntakeServices:
    compliance: RepositoryCompliancePort
    quality: QualityPlanPort
    reports: RoleReportsPort
