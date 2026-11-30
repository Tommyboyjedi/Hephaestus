from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest


class CampaignPort(Protocol):
    def run(self, request: DeliveryRequest) -> str: ...
