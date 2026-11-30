from dataclasses import replace

from hephaestus.data_classes.engineering.assignment_campaign_services import (
    AssignmentCampaignServices,
)
from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.review import Review
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class AssignmentCampaign:
    """Historical assignment-wide regression harness; not selected by the CLI."""

    def __init__(self, team: TeamPort, services: AssignmentCampaignServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: DeliveryRequest) -> str:
        job, journal, workspace = request.job, request.journal, request.workspace
        baseline, root, context = request.baseline, request.root, request.context
        plan = self.team.role(RoleRequest(Role.ARCHITECT, root, journal,
                                         replace(context, phase="design"), job.policy, workspace))
        if not isinstance(plan, ArchitectPlan):
            raise EngineeringError("Architect did not produce design")
        scope = self.services.authority.approved_scope(plan, job.policy)
        self.services.registry.apply(root, RegistryUpdateRequest(baseline, plan, job.policy))
        context = replace(context, architecture=plan, approved_source_paths=scope)
        delivery = self.services.test_preparation.prepare(DeliveryRequest(
            job, journal, workspace, baseline, root, plan.contracts, workspace.freeze_tests(), scope, context))
        context = delivery.context
        if context.feedback is not None:
            return self.services.delivery.run(delivery)
        preflight = self.team.role(RoleRequest(Role.REVIEWER, root, journal, replace(
            context, phase="preflight", candidate_diff=self.services.repository.diff(baseline, root)),
            job.policy, workspace))
        if isinstance(preflight, Review) and self.services.reports.review_approved(preflight):
            context = replace(context, preflight=preflight, feedback=Feedback(
                "New tests frozen; baseline green, new tests red; preflight approved."))
        else:
            context = replace(context, feedback=Feedback("Preflight rejected",
                              review=preflight if isinstance(preflight, Review) else None))
        return self.services.delivery.run(replace(delivery, context=context))
