from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.test_dispute import TestDispute


class TestDisputeReviewPort(Protocol):
    def assess(self, request: DeliveryRequest, check: BehaviourCheck) -> TestDispute | None: ...
