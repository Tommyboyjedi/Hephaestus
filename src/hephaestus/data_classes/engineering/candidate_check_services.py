from dataclasses import dataclass

from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class CandidateCheckServices:
    standards: StandardsPort
    compliance: RepositoryCompliancePort
    quality: QualityPlanPort
