from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.file_proposal import FileProposal


class FocusedTestsPort(Protocol):
    def validate(self, request: RoleRequest, proposal: FileProposal) -> tuple[str, ...]: ...
    def apply(self, request: RoleRequest, proposal: FileProposal) -> tuple[str, ...]: ...
