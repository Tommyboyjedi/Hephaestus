from typing import Protocol

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role


class RoleAuthorityPort(Protocol):
    def escalation(self, role: Role, response: RoleResponse) -> Escalation | None: ...
    def approved_scope(self, plan: ArchitectPlan, policy: Policy) -> tuple[str, ...]: ...
    def validate_source_proposal(self, response: RoleResponse, scope: tuple[str, ...]) -> None: ...
