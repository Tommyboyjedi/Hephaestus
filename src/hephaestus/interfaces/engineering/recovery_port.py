from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.repository.checkpoint import Checkpoint


class RecoveryPort(Protocol):
    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest: ...
