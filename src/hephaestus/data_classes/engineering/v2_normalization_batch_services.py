from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_legacy_migration_port import V2LegacyMigrationPort
from hephaestus.interfaces.engineering.v2_normalization_repair_port import (
    V2NormalizationRepairPort,
)
from hephaestus.interfaces.engineering.v2_registry_adoption_port import V2RegistryAdoptionPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort


@dataclass(frozen=True)
class V2NormalizationBatchServices:
    inventory: InventoryPort
    repair: V2NormalizationRepairPort
    compliance: RepositoryCompliancePort
    verification: V2VerificationPort
    adoption: V2RegistryAdoptionPort
    migration: V2LegacyMigrationPort
