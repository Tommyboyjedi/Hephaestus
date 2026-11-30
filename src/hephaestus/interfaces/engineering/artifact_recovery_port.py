from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.repository.checkpoint import Checkpoint


class ArtifactRecoveryPort(Protocol):
    def correct(self, role: RoleRequest, rejection: tuple[RoleFailure, Checkpoint]) -> RoleRequest | BehaviourSubdivision: ...
