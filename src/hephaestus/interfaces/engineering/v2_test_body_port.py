from typing import Protocol

from hephaestus.data_classes.engineering.v2_test_body_request import V2TestBodyRequest


class V2TestBodyPort(Protocol):
    def render(self, request: V2TestBodyRequest) -> str: ...
