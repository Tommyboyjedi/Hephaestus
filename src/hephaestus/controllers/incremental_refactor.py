import json
from dataclasses import replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.refactor_request import RefactorRequest
from hephaestus.data_classes.engineering.refactor_services import RefactorServices
from hephaestus.data_classes.engineering.refactor_state import RefactorState
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.compliance_report import ComplianceReport
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class IncrementalRefactor:
    def __init__(self, team: TeamPort, services: RefactorServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: RefactorRequest) -> DeliveryRequest:
        delivery = request.delivery
        report = self.services.candidate.assess(request)
        checkpoint = self._capture(delivery, request.role.value + "-functional")
        state = RefactorState(delivery, request.proposal, report, checkpoint)
        for _ in range(delivery.job.policy.limits.refactor_rounds):
            if not state.report.findings:
                return self._finish(state, request.role)
            state = self._round(state, request)
        if state.report.findings:
            raise EngineeringError("Incremental refactoring round budget exhausted")
        return self._finish(state, request.role)

    def _round(self, state: RefactorState, original: RefactorRequest) -> RefactorState:
        delivery = state.delivery
        role = original.role
        target = state.report.findings[0]
        phase = "test_refactor" if role == Role.TESTER else "source_refactor"
        evidence = replace(delivery.context, phase=phase, refactor_target=target.rule + ": " + target.diagnostic,
                           provisional_tests=state.proposal if role == Role.TESTER else None,
                           prior_rejections=0, report_correction="", rejected_report=None, missing_trace_ids=())
        try:
            while True:
                if role == Role.TESTER:
                    self.services.checkpoints.restore(delivery.root, original.baseline)
                commission = self.team.commission(RoleRequest(role, delivery.root, delivery.journal,
                    evidence, delivery.job.policy, delivery.workspace))
                proposal = commission.response
                if not isinstance(proposal, FileProposal):
                    raise EngineeringError("Refactoring must produce an authorized file proposal")
                trial = self.services.candidate.apply(replace(original, delivery=delivery, proposal=state.proposal), proposal)
                diagnostic = trial.diagnostic
                if not diagnostic:
                    revised = replace(delivery, context=trial.evidence)
                    report = self.services.candidate.assess(replace(original, delivery=revised, proposal=proposal))
                    if self._progress(state.report, report):
                        if role == Role.TESTER:
                            revised = self._oracle(revised)
                        checkpoint = self._capture(revised, role.value + "-refactor")
                        delivery.journal.record("refactor-accepted", json.dumps({
                            "rule": target.rule, "manifest": checkpoint.manifest.fingerprint,
                            "remaining": [item.rule for item in report.findings]}))
                        return RefactorState(revised, proposal, report, checkpoint)
                    diagnostic = ("Targeted rule still fails or a previously satisfied rule regressed: "
                                  + "; ".join(f"{item.rule}: {item.diagnostic}" for item in report.findings))
                self.services.checkpoints.restore(delivery.root, state.checkpoint)
                delivery.journal.record("refactor-rejected", json.dumps({
                    "rule": target.rule, "diagnostic": diagnostic, "correction": commission.rejections}))
                if commission.rejections >= delivery.job.policy.limits.report_corrections:
                    raise EngineeringError("Refactoring correction exhausted: " + diagnostic)
                evidence = replace(evidence, prior_rejections=commission.rejections + 1,
                                   report_correction=diagnostic, rejected_report=proposal,
                                   feedback=trial.evidence.feedback)
        except Exception:
            self.services.checkpoints.restore(delivery.root, state.checkpoint)
            raise

    def _oracle(self, request: DeliveryRequest) -> DeliveryRequest:
        evidence = replace(request.context, phase="oracle_review", oracle_assessment=None)
        assessment = self.team.role(RoleRequest(Role.REVIEWER, request.root, request.journal,
            evidence, request.job.policy, request.workspace))
        if not isinstance(assessment, TestAssessment) or assessment.verdict != "pass":
            raise EngineeringError("Refactored test oracle rejected; previous checkpoint restored")
        return replace(request, context=replace(request.context, oracle_assessment=assessment))

    def _progress(self, before: ComplianceReport, after: ComplianceReport) -> bool:
        previous = {item.rule for item in before.findings}
        remaining = {item.rule for item in after.findings}
        return before.findings[0].rule not in remaining and remaining <= previous

    def _capture(self, request: DeliveryRequest, label: str) -> Checkpoint:
        focus = request.context.active_behaviour
        assert focus is not None
        record = request.journal.record("refactor-checkpoint", json.dumps({
            "behaviour": focus.id, "stage": label, "manifest": request.workspace.current_manifest().fingerprint}))
        return self.services.checkpoints.capture(request.root, record.with_suffix(""))

    def _finish(self, state: RefactorState, role: Role) -> DeliveryRequest:
        context = state.delivery.context
        if role == Role.TESTER:
            context = replace(context, test_lint_evidence=state.report.logs)
        proposal = state.proposal if role == Role.TESTER else state.delivery.test_proposal
        return replace(state.delivery, test_proposal=proposal,
                       context=replace(context, refactor_target="", provisional_tests=None))
