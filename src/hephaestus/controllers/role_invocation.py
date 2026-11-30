import json
import shutil
from dataclasses import asdict
from subprocess import TimeoutExpired
from time import monotonic

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.invocation_services import InvocationServices
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.agent import Agent


class RoleInvocation:
    def __init__(self, agent: Agent, services: InvocationServices) -> None:
        self.agent = agent
        self.services = services

    def invoke(self, request: RoleRequest) -> RoleResponse:
        role, root, journal, evidence = request.role, request.root, request.journal, request.evidence
        if len(list(journal.root.glob("*-role-start.json"))) >= self.services.limits.role_invocations:
            self._block(request, (FailureKind.BUDGET, "Total role invocation budget exhausted"))
            raise EngineeringError("Total role invocation budget exhausted")
        before = self.services.inventory.scan(root)
        checkpoint = before.fingerprint
        view = journal.root / "agent-view"
        if view.exists():
            shutil.rmtree(view)
        shutil.copytree(root, view)
        path = journal.record(role.value + "-input", json.dumps(asdict(evidence))).with_suffix(".raw")
        instruction = self.services.prompts.render(role, evidence)
        path.with_suffix(".prompt").write_text(instruction, encoding="utf-8")
        metadata = {"role": role.value, "phase": evidence.phase, "checkpoint": checkpoint,
                    "artifact": path.name, "correction": evidence.report_correction,
                    "behaviour": evidence.active_behaviour.id if evidence.active_behaviour else None}
        journal.record("role-start", json.dumps(metadata))
        start = monotonic()
        outcome = "execution_failed"
        try:
            try:
                response = self.agent.execute(Assignment(role, view, instruction, path, evidence.phase,
                    " ".join((evidence.task, *evidence.source_scope, *evidence.test_scope,
                              *evidence.approved_source_paths)), evidence.active_behaviour is not None))
            except (EngineeringError, TimeoutExpired, OSError) as error:
                self._block(request, (FailureKind.EXECUTION, "Agent invocation failed: " + str(error)))
                raise
            journal.record(role.value + "-output", self.services.codec.encode(response))
            outcome = "report_returned"
        finally:
            shutil.rmtree(view)
            if self.services.inventory.scan(root) != before:
                self._block(request, (FailureKind.INTEGRITY, "Agent modified canonical candidate"))
                raise EngineeringError("Agent modified canonical candidate")
            journal.record("role-finish", json.dumps({**metadata, "outcome": outcome,
                           "elapsed_seconds": monotonic() - start}))
        return response

    def _block(self, request: RoleRequest, fault: tuple[FailureKind, str]) -> None:
        kind, diagnostic = fault
        event = RoleFailure(kind, request.role, request.evidence.phase, diagnostic, 0)
        request.journal.record("role-failure", json.dumps(asdict(event)))
        request.journal.record_escalation(Blocker(request.role.value, diagnostic))
