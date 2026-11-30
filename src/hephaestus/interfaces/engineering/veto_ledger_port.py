from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.role_response import RoleResponse


class VetoLedgerPort(Protocol):
    def check(self, request: RoleRequest) -> None: ...
    def record(self, request: RoleRequest, response: RoleResponse) -> None: ...
