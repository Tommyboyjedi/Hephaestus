from dataclasses import dataclass

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.interfaces.engineering.v2_leaf_dispatch_port import V2LeafDispatchPort
from hephaestus.interfaces.engineering.v2_leaf_transition_port import V2LeafTransitionPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


@dataclass(frozen=True)
class V2LeafRunServices:
    inventory: InventoryPort
    checkpoints: CheckpointPort
    transition: V2LeafTransitionPort
    dispatch: V2LeafDispatchPort
    recovery: V2RecoveryPolicy
