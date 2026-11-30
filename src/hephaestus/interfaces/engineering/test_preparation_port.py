from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest


class TestPreparationPort(Protocol):
    def prepare(self, request: DeliveryRequest) -> DeliveryRequest: ...
