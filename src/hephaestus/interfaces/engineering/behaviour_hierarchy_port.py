from typing import Protocol

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.behaviour_tree import BehaviourTree
from hephaestus.data_classes.reports.role_failure import RoleFailure


class BehaviourHierarchyPort(Protocol):
    def roots(self, specification: BehaviourSpecification, limits: EngineeringLimits) -> BehaviourTree: ...
    def prepare(self, request: RoleRequest, failure: RoleFailure) -> RoleRequest: ...
    def expand(self, request: RoleRequest, proposal: BehaviourSpecification) -> BehaviourSubdivision: ...
