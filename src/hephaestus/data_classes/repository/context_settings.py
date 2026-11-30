from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.repository.repository_index_port import RepositoryIndexPort


@dataclass(frozen=True)
class ContextSettings:
    limits: EngineeringLimits
    inventory: InventoryPort
    index: RepositoryIndexPort
