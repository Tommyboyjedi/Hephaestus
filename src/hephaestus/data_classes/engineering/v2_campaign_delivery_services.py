from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.interfaces.engineering.v2_leaf_factory_port import V2LeafFactoryPort
from hephaestus.interfaces.engineering.v2_subdivision_port import V2SubdivisionPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2CampaignDeliveryServices:
    inventory: InventoryPort
    factory: V2LeafFactoryPort
    inputs: V2LeafInputs
    journal_factory: Callable[[Path], JournalPort]
    subdivision: V2SubdivisionPort
