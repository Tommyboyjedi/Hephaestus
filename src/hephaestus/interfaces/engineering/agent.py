from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from hephaestus.data_classes.engineering.assignment import Assignment

if TYPE_CHECKING:
    from hephaestus.data_classes.reports.role_response import RoleResponse


class Agent(Protocol):
    def execute(self, assignment: Assignment) -> RoleResponse: ...
