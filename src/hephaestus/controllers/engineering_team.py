import json
import shutil
from dataclasses import asdict, replace
from subprocess import TimeoutExpired

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.team_services import TeamServices
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.consultation import Consultation
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.agent import Agent


class EngineeringTeam:
    def __init__(self, agent: Agent, services: TeamServices) -> None:
        self.agent = agent
        self.services = services

    def role(self, request: RoleRequest) -> RoleResponse:
        role, journal, evidence = request.role, request.journal, request.evidence
        handover = evidence
        for attempt in range(self.services.limits.consultations + 1):
            response = self._validated_invoke(replace(request, evidence=handover))
            route = self.services.authority.escalation(role, response)
            if route is None:
                return response
            journal.record("handover", json.dumps({
                "source": role.value, "target": route.target, "reason": route.reason}))
            if route.target == "operator":
                journal.record_escalation(Blocker(role.value, route.reason))
                raise EngineeringError(route.reason)
            if attempt == self.services.limits.consultations:
                journal.record_escalation(Blocker(role.value, "Consultation budget exhausted"))
                raise EngineeringError("Consultation budget exhausted")
            advice = self._invoke(replace(request, role=Role(route.target), evidence=replace(
                evidence, phase="consultation", requester=role.value, question=route.reason)))
            try:
                clarification = self.services.reports.validate_advice(advice)
            except EngineeringError as error:
                journal.record_escalation(Blocker(route.target, str(error)))
                raise
            if clarification.requires_operator:
                journal.record_escalation(Blocker(route.target, clarification.advice))
                raise EngineeringError(clarification.advice)
            handover = replace(handover, consultations=(*handover.consultations,
                Consultation(route.target, route.reason, clarification.advice)))
        raise AssertionError("Unreachable consultation state")

    def _validated_invoke(self, request: RoleRequest) -> RoleResponse:
        for attempt in range(self.services.limits.report_corrections + 1):
            response = self._invoke(request)
            if isinstance(response, Escalation):
                return response
            try:
                self.services.reports.validate_report((request.role, request.evidence.phase), response)
                return response
            except EngineeringError as error:
                if request.role != Role.REVIEWER or not isinstance(response, Review):
                    raise
                request.journal.record("review-report-rejected", json.dumps(str(error)))
                if attempt == self.services.limits.report_corrections:
                    request.journal.record_escalation(Blocker("reviewer", "Review report correction exhausted: " + str(error)))
                    raise
                request = replace(request, evidence=replace(request.evidence, report_correction=str(error)))
        raise AssertionError("Unreachable report correction state")

    def _invoke(self, request: RoleRequest) -> RoleResponse:
        role, root, journal, evidence = (
            request.role, request.root, request.journal, request.evidence)
        before = self.services.inventory.scan(root)
        view = journal.root / "agent-view"
        if view.exists():
            shutil.rmtree(view)
        shutil.copytree(root, view)
        path = journal.record(role.value + "-input", json.dumps(asdict(evidence))).with_suffix(".raw")
        instruction = self.services.prompts.render(role, evidence)
        path.with_suffix(".prompt").write_text(instruction, encoding="utf-8")
        try:
            try:
                response = self.agent.execute(Assignment(role, view, instruction, path, evidence.phase,
                    " ".join((evidence.task, *evidence.source_scope, *evidence.test_scope, *evidence.approved_source_paths))))
            except (EngineeringError, TimeoutExpired, OSError) as error:
                journal.record_escalation(Blocker(role.value, "Agent invocation failed: " + str(error)))
                raise
            journal.record(role.value + "-output", self.services.codec.encode(response))
        finally:
            shutil.rmtree(view)
        if self.services.inventory.scan(root) != before:
            raise EngineeringError("Agent modified canonical candidate")
        return response

    def verify(self, request: VerificationRequest) -> int:
        root, journal = request.root, request.journal
        before = self.services.inventory.scan(root)
        target = journal.root / "verification-view"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(root, target)
        try:
            result = self.services.verifier.execute(request.command, target)
            journal.record("verification", json.dumps({
                "command": request.command, "code": result.code, "output": result.output}))
            if not self.services.inventory.scan(target).includes(before):
                raise EngineeringError("Verifier modified tracked inputs in its execution view")
        finally:
            shutil.rmtree(target)
        if self.services.inventory.scan(root) != before:
            raise EngineeringError("Verifier modified canonical candidate")
        return result.code
