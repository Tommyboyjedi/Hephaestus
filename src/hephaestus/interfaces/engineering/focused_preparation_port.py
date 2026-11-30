from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.repository.checkpoint import Checkpoint


class FocusedPreparationPort(Protocol):
    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision: ...
