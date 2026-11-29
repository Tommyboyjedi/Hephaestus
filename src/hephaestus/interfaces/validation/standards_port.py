from typing import Protocol

from hephaestus.data_classes.engineering.standards_request import StandardsRequest


class StandardsPort(Protocol):
    def check(self, request: StandardsRequest) -> None: ...
    def check_tests(self, request: StandardsRequest) -> None: ...
