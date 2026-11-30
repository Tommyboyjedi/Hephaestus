from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.behaviour_completion import BehaviourCompletion
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision


class FocusedDeliveryPort(Protocol):
    def run(self, request: DeliveryRequest) -> BehaviourCompletion | BehaviourSubdivision: ...
