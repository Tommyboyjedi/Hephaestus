from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.refactor_request import RefactorRequest


class RefactorPort(Protocol):
    def run(self, request: RefactorRequest) -> DeliveryRequest: ...
