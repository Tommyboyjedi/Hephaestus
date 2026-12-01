from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.test_logic import TestLogic


class TestScaffoldPort(Protocol):
    def assemble(self, request: RoleRequest, logic: TestLogic) -> FileProposal: ...
