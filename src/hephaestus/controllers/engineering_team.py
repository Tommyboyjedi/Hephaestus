import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.team_services import TeamServices
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.consultation import Consultation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_commission import RoleCommission
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.role_invocation_port import RoleInvocationPort


class EngineeringTeam:
    def __init__(self, invocation: RoleInvocationPort, services: TeamServices) -> None:
        self.invocation = invocation
        self.services = services

    def role(self, request: RoleRequest) -> RoleResponse:
        return self.commission(request).response

    def commission(self, request: RoleRequest) -> RoleCommission:
        role, journal = request.role, request.journal
        evidence = self.services.submission.context(request)
        request = replace(request, evidence=evidence)
        self.services.vetoes.check(request)
        handover = replace(evidence, commissioned_source_paths=self.services.authority.commissioned_scope(request))
        corrections, consultations = evidence.prior_rejections, 0
        while True:
            current = replace(request, evidence=handover)
            raw = self.invocation.invoke(current)
            response = self.services.submission.prepare(current, self.services.trace_repair.resolve(current, raw))
            if response is not raw:
                journal.record("controller-assembled-report", json.dumps(asdict(response)))
            if (role == Role.ARCHITECT and isinstance(response, ArchitectPlan)
                    and response.source_paths_omitted and not response.source_paths
                    and handover.commissioned_source_paths):
                journal.record("scope-bound", json.dumps({"phase": evidence.phase,
                               "source_paths": handover.commissioned_source_paths, "origin": "operator_authority"}))
                response = replace(response, source_paths=handover.commissioned_source_paths,
                                   source_paths_omitted=False)
            failure = self.services.submission.validate(current, response)
            if failure is not None:
                kind, diagnostic = failure
                event = RoleFailure(kind, role, evidence.phase, diagnostic, corrections)
                journal.record("role-failure", json.dumps(asdict(event)))
                if role == Role.REVIEWER:
                    journal.record("review-report-rejected", json.dumps(diagnostic))
                if kind == FailureKind.AUDIT_DISPUTE:
                    journal.record_escalation(Blocker(role.value, diagnostic))
                    raise EngineeringError(diagnostic)
                if corrections >= self.services.limits.report_corrections:
                    if (evidence.active_behaviour is not None and not evidence.parent_closure and evidence.phase == "test_design"
                            and (kind in (FailureKind.REPORT, FailureKind.FACT)
                                 or kind == FailureKind.AUTHORITY and isinstance(response, (FileProposal, ArchitectPlan)))):
                        return RoleCommission(self.subdivide(current, event), corrections + 1)
                    label = "Review report" if role == Role.REVIEWER else role.value + " report"
                    journal.record_escalation(Blocker(role.value, label + " correction exhausted: " + diagnostic))
                    raise EngineeringError(diagnostic)
                corrections += 1
                handover = self.services.trace_repair.prepare(replace(handover, report_correction=diagnostic,
                    prior_rejections=corrections), response)
                if kind == FailureKind.MECHANICAL:
                    handover = replace(handover, rejected_report=raw)
                continue
            route = self.services.authority.escalation(role, response)
            if route is None:
                self.services.vetoes.record(request, response)
                journal.record("role-valid", json.dumps({"role": role.value, "phase": evidence.phase,
                               "corrections": corrections, "consultations": consultations}))
                return RoleCommission(response, corrections)
            if route.target == "operator" or consultations >= self.services.limits.consultations:
                reason = route.reason if route.target == "operator" else "Consultation budget exhausted"
                journal.record_escalation(Blocker(role.value, reason))
                raise EngineeringError(reason)
            consultations += 1
            journal.record("handover", json.dumps({
                "source": role.value, "target": route.target, "reason": route.reason}))
            advice = self.invocation.invoke(replace(request, role=Role(route.target), evidence=replace(
                evidence, phase="consultation", requester=role.value, question=route.reason)))
            try:
                clarification = self.services.reports.validate_advice(advice)
            except EngineeringError as error:
                journal.record("role-failure", json.dumps(asdict(RoleFailure(
                    FailureKind.REPORT, Role(route.target), "consultation", str(error), 0))))
                journal.record_escalation(Blocker(route.target, str(error)))
                raise
            if clarification.requires_operator:
                journal.record_escalation(Blocker(route.target, clarification.advice))
                raise EngineeringError(clarification.advice)
            handover = replace(handover, consultations=(*handover.consultations,
                Consultation(route.target, route.reason, clarification.advice)))

    def subdivide(self, request: RoleRequest, failure: RoleFailure) -> BehaviourSubdivision:
        commission = self.services.hierarchy.prepare(request, failure)
        proposal = self.role(commission)
        if not isinstance(proposal, BehaviourSpecification):
            raise EngineeringError("Subdivision did not produce a valid child specification")
        result = self.services.hierarchy.expand(commission, proposal)
        request.journal.record("behaviour-subdivided", json.dumps(asdict(result)))
        return result

    def verify(self, request: VerificationRequest) -> int:
        return self.services.verification.verify(request)

    def verify_red(self, request: VerificationRequest) -> RedAssessment:
        return self.services.verification.verify_red(request)
