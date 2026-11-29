import json
from dataclasses import replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.delivery_services import DeliveryServices
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class Delivery:
    def __init__(self, team: TeamPort, services: DeliveryServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: DeliveryRequest) -> str:
        job, journal, workspace = request.job, request.journal, request.workspace
        baseline, root = request.baseline, request.root
        context = request.context
        for attempt in range(job.policy.max_attempts):
            context = replace(context, attempt=attempt + 1)
            response = self.team.role(RoleRequest(Role.DEVELOPER, root, journal,
                                                 replace(context, phase="implementation")))
            try:
                self.services.authority.validate_source_proposal(response, request.scope)
                if not isinstance(response, FileProposal):
                    raise EngineeringError("Developer did not propose source")
                workspace.apply(Role.DEVELOPER, response)
                changed = tuple(item.path for item in workspace.current_manifest().entries
                                if workspace.baseline.get(item.path) != item.digest
                                and not request.frozen.contains(item.path))
                self.services.standards.check(StandardsRequest(
                    baseline, root, changed, request.contracts, job.policy.exceptions))
                tests = tuple(item.path for item in request.frozen.entries
                              if item.path.startswith('tests/')
                              and workspace.baseline.get(item.path) is None)
                self.services.standards.check_tests(StandardsRequest(baseline, root, tests, (), ()))
                issues = self.services.compliance.inspect(root)
                if issues:
                    raise EngineeringError("Whole repository noncompliant: " + "; ".join(issues))
            except (EngineeringError, SyntaxError) as error:
                context = replace(context, feedback=Feedback(str(error)))
                journal.record("rejected", json.dumps(str(error)))
                workspace.assert_frozen(request.frozen)
                continue
            workspace.assert_frozen(request.frozen)
            codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                          for command in (*job.policy.verify, job.policy.red,
                                          *self.services.quality.commands(root)))
            evidence = replace(context, verification_codes=codes,
                               candidate_diff=self.services.repository.diff(baseline, root),
                               verification_logs=journal.verification_logs(len(codes)))
            assessment = self.team.role(RoleRequest(Role.TESTER, root, journal,
                                                   replace(evidence, phase="test_review")))
            if not isinstance(assessment, TestAssessment):
                raise EngineeringError("Tester did not assess candidate")
            review = self.team.role(RoleRequest(Role.REVIEWER, root, journal, replace(
                evidence, phase="final_review", test_assessment=assessment,
                developer_summary=response.description)))
            if not isinstance(review, Review):
                raise EngineeringError("Reviewer did not assess candidate")
            workspace.assert_frozen(request.frozen)
            if (all(code == 0 for code in codes) and self.services.reports.test_approved(assessment)
                    and self.services.reports.review_approved(review)):
                journal.record("accepted-manifest", json.dumps({
                    item.path: item.digest for item in workspace.current_manifest().entries}))
                return "accepted"
            context = replace(context, feedback=Feedback("Correction required", codes,
                                                         assessment, review, evidence.verification_logs))
        journal.record_escalation(Blocker("controller", "Correction budget exhausted",
                                          feedback=context.feedback))
        raise EngineeringError("Correction budget exhausted")
