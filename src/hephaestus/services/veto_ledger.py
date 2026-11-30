import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class VetoLedger:
    def __init__(self, inventory: InventoryPort) -> None:
        self.inventory = inventory

    def check(self, request: RoleRequest) -> None:
        if request.role not in (Role.REVIEWER, Role.TESTER):
            return
        key = self._key(request)
        for path in request.journal.root.glob("*-role-veto.json"):
            if json.loads(path.read_text())["key"] == key:
                reason = "Valid veto remains binding on unchanged review assignment"
                request.journal.record_escalation(Blocker(request.role.value, reason))
                raise EngineeringError(reason)

    def record(self, request: RoleRequest, response: RoleResponse) -> None:
        if (isinstance(response, Review) and response.verdict == "reject"
                or isinstance(response, TestAssessment) and response.verdict == "fail"):
            request.journal.record("role-veto", json.dumps({
                "key": self._key(request), "role": request.role.value,
                "phase": request.evidence.phase, "findings": response.findings}))

    def _key(self, request: RoleRequest) -> str:
        evidence = request.evidence
        phase = "preflight" if evidence.phase == "recovery_preflight" else evidence.phase
        plan = asdict(evidence.architecture) if phase.endswith("preflight") and evidence.architecture else None
        return json.dumps({"role": request.role.value, "phase": phase,
                           "manifest": self.inventory.scan(request.root).fingerprint,
                           "task": evidence.task, "plan": plan,
                           "behaviour": evidence.active_behaviour.id if evidence.active_behaviour else None}, sort_keys=True)
