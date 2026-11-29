from typing import Protocol

from hephaestus.data_classes.reports.role_response import RoleResponse


class ReportCodecPort(Protocol):
    def decode(self, text: str) -> RoleResponse: ...
    def encode(self, response: RoleResponse) -> str: ...
