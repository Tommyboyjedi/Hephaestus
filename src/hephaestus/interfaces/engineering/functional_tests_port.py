from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.file_proposal import FileProposal


class FunctionalTestsPort(Protocol):
    def red(self, request: DeliveryRequest, proposal: FileProposal) -> BehaviourCheck: ...
    def green(self, request: DeliveryRequest) -> BehaviourCheck: ...
