from dataclasses import dataclass

from hephaestus.interfaces.engineering.behaviour_verification_port import BehaviourVerificationPort
from hephaestus.interfaces.engineering.focused_delivery_port import FocusedDeliveryPort
from hephaestus.interfaces.engineering.focused_preparation_port import FocusedPreparationPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort


@dataclass(frozen=True)
class BehaviourCampaignServices:
    preparation: FocusedPreparationPort
    delivery: FocusedDeliveryPort
    verification: BehaviourVerificationPort
    checkpoints: CheckpointPort
