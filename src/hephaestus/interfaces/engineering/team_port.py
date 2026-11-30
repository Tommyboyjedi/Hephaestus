from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.role_commission import RoleCommission
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.verification.red_assessment import RedAssessment


class TeamPort(Protocol):
    def role(self, request: RoleRequest) -> RoleResponse: ...
    def commission(self, request: RoleRequest) -> RoleCommission: ...
    def subdivide(self, request: RoleRequest, failure: RoleFailure) -> BehaviourSubdivision: ...
    def verify(self, request: VerificationRequest) -> int: ...
    def verify_red(self, request: VerificationRequest) -> RedAssessment: ...
