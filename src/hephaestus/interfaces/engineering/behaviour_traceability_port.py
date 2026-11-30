from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.role_response import RoleResponse


class BehaviourTraceabilityPort(Protocol):
    def validate(self, request: RoleRequest, response: RoleResponse) -> None: ...
