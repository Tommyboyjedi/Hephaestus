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
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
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
        role, journal, evidence = request.role, request.journal, request.evidence
        self.services.vetoes.check(request)
        handover = replace(evidence, commissioned_source_paths=self.services.authority.commissioned_scope(request))
        corrections, consultations = 0, 0
        while True:
            current = replace(request, evidence=handover)
            response = self.services.trace_repair.resolve(current, self.invocation.invoke(current))
            if (role == Role.ARCHITECT and isinstance(response, ArchitectPlan)
                    and response.source_paths_omitted and not response.source_paths
                    and handover.commissioned_source_paths):
                journal.record("scope-bound", json.dumps({"phase": evidence.phase,
                               "source_paths": handover.commissioned_source_paths, "origin": "operator_authority"}))
                response = replace(response, source_paths=handover.commissioned_source_paths,
                                   source_paths_omitted=False)
            failure = self._validate(current, response)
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
                    if (evidence.active_behaviour is not None and evidence.phase != "behaviour_split"
                            and (kind in (FailureKind.REPORT, FailureKind.FACT)
                                 or kind == FailureKind.AUTHORITY and isinstance(response, (FileProposal, ArchitectPlan)))):
                        return self._subdivide(current, event)
                    label = "Review report" if role == Role.REVIEWER else role.value + " report"
                    journal.record_escalation(Blocker(role.value, label + " correction exhausted: " + diagnostic))
                    raise EngineeringError(diagnostic)
                corrections += 1
                handover = self.services.trace_repair.prepare(replace(handover, report_correction=diagnostic), response)
                continue
            route = self.services.authority.escalation(role, response)
            if route is None:
                self.services.vetoes.record(request, response)
                journal.record("role-valid", json.dumps({"role": role.value, "phase": evidence.phase,
                               "corrections": corrections, "consultations": consultations}))
                return response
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

    def _validate(self, request: RoleRequest, response: RoleResponse) -> tuple[FailureKind, str] | None:
        try:
            if not isinstance(response, Escalation):
                self.services.reports.validate_report((request.role, request.evidence.phase), response)
                self._validate_trace(request, response)
        except EngineeringError as error:
            return FailureKind.REPORT, str(error)
        try:
            self.services.authority.escalation(request.role, response)
            if (request.role == Role.TESTER and request.evidence.active_behaviour is not None
                    and isinstance(response, FileProposal) and request.evidence.phase == "test_design"):
                self.services.focused_tests.validate(request, response)
            else:
                self.services.authority.validate_submission(request, response)
        except EngineeringError as error:
            return FailureKind.AUTHORITY, str(error)
        return self.services.facts.check(request, response) if isinstance(response, Review) else None

    def _validate_trace(self, request: RoleRequest, response: RoleResponse) -> None:
        if request.evidence.phase == "behaviour_split" and isinstance(response, BehaviourSpecification):
            self.services.hierarchy.expand(request, response)
        else:
            self.services.traceability.validate(request, response)

    def _subdivide(self, request: RoleRequest, failure: RoleFailure) -> BehaviourSubdivision:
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
