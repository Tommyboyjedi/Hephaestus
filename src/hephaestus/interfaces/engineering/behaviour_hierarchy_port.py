from typing import Protocol

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_tree import BehaviourTree


class BehaviourHierarchyPort(Protocol):
    def roots(self, specification: BehaviourSpecification, limits: EngineeringLimits) -> BehaviourTree: ...
    def expand(self, request: RoleRequest, proposal: BehaviourSpecification) -> BehaviourTree: ...
