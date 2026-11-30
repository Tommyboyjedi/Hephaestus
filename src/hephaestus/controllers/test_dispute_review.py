from dataclasses import replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_dispute import TestDispute
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class TestDisputeReview:
    def __init__(self, team: TeamPort) -> None:
        self.team = team

    def assess(self, request: DeliveryRequest, check: BehaviourCheck) -> TestDispute | None:
        green, feedback = check.evidence.green_assessment, check.evidence.feedback
        focus = request.context.active_behaviour
        if green is None or feedback is None or focus is None or not green.structured or green.defects or not green.code:
            return None
        failed = tuple(identity for identity, outcome in green.outcomes if outcome == "failure")
        selectors = tuple(selector for selector in request.context.test_selectors
                          if any(identity.startswith(selector + ":") for identity in failed))
        if not failed or any(not any(identity.startswith(selector + ":") for selector in selectors)
                             for identity in failed):
            return None
        evidence = replace(check.evidence, phase="oracle_dispute", test_assessment=None,
                           oracle_assessment=None, disputed_selectors=selectors, prior_rejections=0,
                           report_correction="", rejected_report=None, missing_trace_ids=())
        assessment = self.team.role(RoleRequest(Role.REVIEWER, request.root, request.journal,
                                               evidence, request.job.policy, request.workspace))
        if not isinstance(assessment, TestAssessment):
            raise EngineeringError("Test dispute requires independent oracle assessment")
        if assessment.verdict == "pass":
            return None
        if (not any(selector in assessment.evidence for selector in selectors)
                or not any(ref in assessment.evidence for ref in focus.request_refs)):
            raise EngineeringError("Rejected test oracle lacks exact failed selector and requirement evidence")
        return TestDispute(assessment, feedback, selectors)
