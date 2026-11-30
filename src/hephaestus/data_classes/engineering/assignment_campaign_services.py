from dataclasses import dataclass

from hephaestus.interfaces.engineering.delivery_port import DeliveryPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.test_preparation_port import TestPreparationPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort


@dataclass(frozen=True)
class AssignmentCampaignServices:
    delivery: DeliveryPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    repository: RepositoryPort
    registry: RegistryUpdatePort
    test_preparation: TestPreparationPort
