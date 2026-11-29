from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest


class DeliveryPort(Protocol):
    def run(self, request: DeliveryRequest) -> str: ...
