import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.step_services import StepServices
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.implementation_result import ImplementationResult
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class StepDelivery:
    def __init__(self, team: TeamPort, services: StepServices) -> None:
        self.team = team
        self.services = services

    def apply(self, request: DeliveryRequest, context: EvidenceContext) -> ImplementationResult:
        if context.architecture is None:
            raise EngineeringError("Implementation requires approved architecture")
        steps = context.architecture.steps
        if not steps:
            return self._apply(request, replace(context, phase="implementation"))
        completed: tuple[str, ...] = ()
        summaries = []
        traces: dict[str, list[str]] = {}
        for step in steps:
            assignment = replace(context, phase="implementation_step", behaviour_step=step,
                                 approved_source_paths=step.source_paths, completed_steps=completed)
            result = self._apply(request, assignment)
            summaries.append(result.summary)
            for item in result.trace:
                traces.setdefault(item.id, []).append(item.evidence)
            completed = (*completed, step.description)
            request.journal.record("implementation-step", json.dumps(asdict(step)))
        if context.specification is None or set(traces) != {item.id for item in context.specification.behaviours}:
            raise EngineeringError("Implementation steps do not cover the frozen behavioural specification")
        return ImplementationResult("; ".join(summaries), tuple(
            BehaviourTrace(key, "; ".join(values)) for key, values in sorted(traces.items())))

    def _apply(self, request: DeliveryRequest, context: EvidenceContext) -> ImplementationResult:
        workspace, root = request.workspace, request.root
        workspace.assert_frozen(request.frozen)
        response = self.team.role(RoleRequest(Role.DEVELOPER, root, request.journal, context,
                                              request.job.policy, workspace))
        self.services.authority.validate_source_proposal(response, context.approved_source_paths)
        if not isinstance(response, FileProposal):
            raise EngineeringError("Developer did not propose source")
        changed = workspace.apply(Role.DEVELOPER, response)
        workspace.assert_frozen(request.frozen)
        self.services.standards.check_step(StandardsRequest(request.baseline, root, changed,
                                         request.contracts, request.job.policy.exceptions))
        return ImplementationResult(response.description, response.trace)
