from dataclasses import replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.interfaces.validation.standards_port import StandardsPort


class FunctionalTests:
    def __init__(self, team: TeamPort, standards: StandardsPort) -> None:
        self.team = team
        self.standards = standards

    def red(self, request: DeliveryRequest, proposal: FileProposal) -> BehaviourCheck:
        policy, context = request.job.policy, request.context
        assessment = self.team.verify_red(VerificationRequest(
            request.root, request.journal, policy.red, context.test_selectors, allow_satisfied=True))
        logs = request.journal.verification_logs(1)
        expected = (0,) if assessment.code == 0 else policy.red_codes
        valid = assessment.structured and not assessment.defects and assessment.code in expected
        gate = RedGateEvidence(assessment, expected, valid)
        evidence = replace(context, test_rationale=proposal.description, test_trace=proposal.trace,
                           red_evidence=logs, red_gate=gate, already_satisfied=assessment.code == 0)
        if valid:
            return BehaviourCheck(evidence)
        return BehaviourCheck(evidence, "Invalid focused red evidence: " + "; ".join(assessment.defects)
                              + f"; code={assessment.code}")

    def green(self, request: DeliveryRequest) -> BehaviourCheck:
        request.workspace.assert_frozen(request.frozen)
        policy, context = request.job.policy, request.context
        selectors = tuple(dict.fromkeys((*context.test_selectors, *(
            selector for item in context.completed_behaviours for selector in item.test_selectors))))
        if not selectors:
            raise EngineeringError("Focused acceptance requires commissioned test identities")
        try:
            self.standards.check_minimal(request.root, request.scope)
        except (EngineeringError, SyntaxError) as error:
            return BehaviourCheck(context, str(error))
        green = self.team.verify_red(VerificationRequest(request.root, request.journal, policy.red,
                                                         selectors, allow_satisfied=True, require_green=True))
        codes = (green.code,)
        logs = request.journal.verification_logs(len(codes))
        evidence = replace(context, verification_codes=codes, green_assessment=green,
                           verification_logs=logs, prior_rejections=0, report_correction="", feedback=None)
        if any(codes) or not green.structured or green.defects:
            diagnostic = "Current functional verification failed"
            if not green.structured or green.defects:
                diagnostic += "; invalid cumulative green evidence: " + "; ".join(
                    green.defects or ("Missing structured pytest results",))
            return BehaviourCheck(replace(evidence, feedback=Feedback(diagnostic, codes, logs=logs)), diagnostic)
        return BehaviourCheck(evidence)
