from dataclasses import replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.focused_preparation_services import (
    FocusedPreparationServices,
)
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class FocusedPreparation:
    def __init__(self, team: TeamPort, services: FocusedPreparationServices) -> None:
        self.team = team
        self.services = services

    def prepare(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        design = self._design(request, checkpoint)
        if isinstance(design, BehaviourSubdivision):
            return design
        focus = design.context.active_behaviour
        assert focus is not None
        before = self.services.checkpoints.capture(request.root, request.journal.root / (focus.id + "-pretest"))
        return self.services.tests.prepare(design, before)

    def _design(self, request: DeliveryRequest, checkpoint: Checkpoint) -> DeliveryRequest | BehaviourSubdivision:
        role = self._role(request, (Role.ARCHITECT, "design"))
        while True:
            result = self.team.commission(role)
            plan = result.response
            if isinstance(plan, BehaviourSubdivision):
                return plan
            if not isinstance(plan, ArchitectPlan):
                raise EngineeringError("Focused design must return an ArchitectPlan")
            try:
                scope = self.services.authority.approved_scope(plan, request.job.policy)
                self.services.registry.apply(request.root, RegistryUpdateRequest(
                    checkpoint.path, plan, request.job.policy, preserve_existing=True))
                plan = self.services.standards.prepare_design(request.root, plan)
                contracts = tuple(dict.fromkeys((*request.contracts, *plan.contracts)))
                if len({(c.implementation_file, c.implementation) for c in contracts}) != len(contracts):
                    raise EngineeringError("Focused design conflicts with an accepted contract")
            except (EngineeringError, ValueError, TypeError, KeyError) as error:
                correction = self.services.recovery.correct(role, (RoleFailure(
                    FailureKind.DESIGN_ARTIFACT, Role.ARCHITECT, "design", str(error), result.rejections), checkpoint))
                if isinstance(correction, BehaviourSubdivision):
                    return correction
                role = correction
                continue
            context = replace(request.context, architecture=plan, approved_source_paths=scope)
            return replace(request, context=context, scope=scope, contracts=contracts)

    def _role(self, request: DeliveryRequest, phase: tuple[Role, str]) -> RoleRequest:
        return RoleRequest(phase[0], request.root, request.journal, replace(request.context, phase=phase[1]),
                           request.job.policy, request.workspace)
