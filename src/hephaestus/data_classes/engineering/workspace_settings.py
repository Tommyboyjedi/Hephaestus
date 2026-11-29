from dataclasses import dataclass

from hephaestus.configuration.policy import Policy
from hephaestus.interfaces.repository.inventory_port import InventoryPort


@dataclass(frozen=True)
class WorkspaceSettings:
    policy: Policy
    inventory: InventoryPort
