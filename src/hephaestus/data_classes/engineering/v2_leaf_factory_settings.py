from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort


@dataclass(frozen=True)
class V2LeafFactorySettings:
    limits: EngineeringLimits
    inventory: InventoryPort
    syntax: SyntaxPort
    compliance: RepositoryCompliancePort
