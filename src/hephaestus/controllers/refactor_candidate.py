from dataclasses import replace

from hephaestus.data_classes.engineering.refactor_candidate_services import (
    RefactorCandidateServices,
)
from hephaestus.data_classes.engineering.refactor_request import RefactorRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.compliance_report import ComplianceReport
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.role import Role


class RefactorCandidate:
    def __init__(self, services: RefactorCandidateServices) -> None:
        self.services = services

    def assess(self, request: RefactorRequest) -> ComplianceReport:
        if request.role == Role.TESTER:
            return self.services.checks.tests(request.delivery, tuple(item.path for item in request.proposal.files))
        return self.services.checks.source(request.delivery)

    def apply(self, request: RefactorRequest, proposal: FileProposal) -> BehaviourCheck:
        delivery, context = request.delivery, request.delivery.context
        if request.role == Role.TESTER:
            return self._tests(request, proposal)
        delivery.workspace.assert_frozen(delivery.frozen)
        delivery.workspace.apply(Role.DEVELOPER, proposal)
        delivery.workspace.assert_frozen(delivery.frozen)
        return self.services.functional.green(replace(delivery, context=replace(
            context, developer_summary=proposal.description, developer_trace=proposal.trace)))

    def _tests(self, request: RefactorRequest, proposal: FileProposal) -> BehaviourCheck:
        delivery, context = request.delivery, request.delivery.context
        paths = {item.path for item in request.proposal.files}
        if paths != {item.path for item in proposal.files} or not self.services.assertions.preserve(
                request.proposal, proposal):
            return BehaviourCheck(context, "Test refactoring must preserve paths, method identities and assertions")
        role = RoleRequest(Role.TESTER, delivery.root, delivery.journal,
                           replace(context, phase="test_refactor"), delivery.job.policy, delivery.workspace)
        selectors = self.services.focused_tests.apply(role, proposal)
        delivery.workspace.assert_frozen(Manifest(tuple(
            item for item in request.baseline.manifest.entries if item.path not in paths)))
        if selectors != context.test_selectors:
            return BehaviourCheck(context, "Test refactoring changed commissioned test identities")
        result = self.services.functional.red(delivery, proposal)
        if result.diagnostic:
            return result
        if result.evidence.red_gate != context.red_gate:
            return BehaviourCheck(result.evidence, "Test refactoring changed the established red/green outcome")
        return result
