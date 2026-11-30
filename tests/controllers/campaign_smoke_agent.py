import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.enums.role import Role
from tests.controllers.campaign_smoke_tests import CampaignSmokeTests
from tests.controllers.smoke_agent import SmokeAgent


class CampaignSmokeAgent:
    def __init__(self, mode: str = "recovery") -> None:
        self.mode = mode
        self.base = SmokeAgent()
        self.tests = CampaignSmokeTests()
        self.calls: list[tuple[str, str, str]] = []

    def execute(self, assignment: Assignment) -> RoleResponse:
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        focus = raw["active_behaviour"]
        identifier = focus["id"] if focus else ""
        self.calls.append((assignment.role.value, assignment.phase, identifier))
        if assignment.phase == "behaviour_split":
            assert focus is not None and raw["subdivision_failure"]["correction"] == 1
            refs = tuple(focus["request_refs"])
            return BehaviourSpecification((
                Behaviour("BH-001", focus["given"], "format directly", focus["then"], refs),
                Behaviour("BH-002", focus["given"], "format through Report", focus["then"], refs),
            ), ())
        if focus is None:
            response = self.base.execute(assignment)
            specification = raw["specification"]
            identifiers = tuple(item["id"] for item in specification["behaviours"]) if specification else ()
            if self.mode == "integrated_veto" and assignment.phase == "test_review":
                return FunctionalAssessment("fail", ("Integrated requirement unmet",), "actual candidate")
            return self._trace(response, identifiers)
        behaviour = Behaviour(identifier, focus["given"], focus["when"], focus["then"], tuple(focus["request_refs"]))
        count = self.calls.count((assignment.role.value, assignment.phase, identifier))
        if assignment.role == Role.ARCHITECT:
            response = self.base.execute(assignment)
            assert isinstance(response, ArchitectPlan)
            if (assignment.workspace / "src/demo/services/lower_formatter.py").exists():
                response = replace(response, architecture_manifest=(assignment.workspace / "architecture.json").read_text())
            if self.mode in ("qualified_contract", "wrong_contract") and identifier == "BH-001":
                contract = response.contracts[0]
                prefix = "services.lower_formatter."
                if self.mode == "wrong_contract" and count == 1:
                    prefix = "services.wrong."
                if self.mode == "wrong_contract" and count == 2:
                    assert "does not match module" in raw["report_correction"]
                    assert raw["prior_rejections"] == 1
                response = replace(response, contracts=(replace(contract,
                    implementation=prefix + contract.implementation,
                    protocol="interfaces.formatter." + contract.protocol,
                    consumer="services.report." + contract.consumer),))
            return self._trace(response, (identifier,))
        if assignment.phase == "oracle_review":
            if self.mode == "refactored_oracle_veto" and identifier == "BH-001" and count == 2:
                assert raw["oracle_assessment"] is None
                return self._trace(FunctionalAssessment("fail", ("Refactored oracle rejected",),
                    "actual refactored test"), (identifier,))
            if self.mode == "oracle_repair" and identifier == "BH-001" and count == 1:
                return FunctionalAssessment("fail", ("Wrong expected result",), "actual assertion")
            return self._trace(FunctionalAssessment("pass", (), "Independent oracle checked"), (identifier,))
        if assignment.phase in ("test_functional", "test_refactor"):
            proposal = self.tests.propose(assignment, behaviour)
            if identifier == "BH-001":
                proposal = self.tests.inject_fault(assignment, (proposal, self.mode, count))
            if self.mode in ("recovery", "parent_veto") and identifier == "BH-002":
                if count == 1:
                    file = proposal.files[0]
                    assert file.content is not None
                    return self._trace(replace(proposal, files=(replace(file, content=file.content +
                        "        raise ValueError('invalid provisional test')\n"),)), (identifier,))
                assert raw["prior_rejections"] == 1 and raw["report_correction"]
                return proposal
            return self._trace(proposal, (identifier,))
        if assignment.role == Role.DEVELOPER:
            proposal = self.base.execute(assignment)
            assert isinstance(proposal, FileProposal)
            if self.mode in ("recovery", "parent_veto") and identifier == "BH-001":
                if count == 2:
                    assert raw["report_correction"] and "outside approved" in raw["report_correction"]
                proposal = replace(proposal, files=(*proposal.files,
                    FileChange("tests/services/test_lower_formatter.py", "forbidden")))
            if identifier == "BH-001" and self.mode in ("source_lint", "source_regression", "source_exhausted"):
                file = proposal.files[0]
                assert file.content is not None
                if assignment.phase == "source_functional":
                    proposal = replace(proposal, files=(replace(file, content="import math\n\n" + file.content),))
                elif self.mode == "source_exhausted" or (self.mode == "source_regression" and count == 1):
                    proposal = replace(proposal, files=(replace(file, content=file.content.replace(".lower()", ".upper()")),))
            if self.mode == "implementation" and identifier == "BH-001" and count == 1:
                file = proposal.files[0]
                assert file.content is not None
                proposal = replace(proposal, files=(replace(file, content=file.content.replace(".lower()", ".upper()")),))
            return self._trace(proposal, (identifier,))
        if self.mode == "parent_veto" and identifier == "BH-002" and raw["parent_closure"] and assignment.phase == "test_review":
            return FunctionalAssessment("fail", ("Original parent remains unmet",), "actual combined tests")
        return self._trace(self.base.execute(assignment), (identifier,))

    def _trace(self, response: RoleResponse, identifiers: tuple[str, ...]) -> RoleResponse:
        if isinstance(response, (ArchitectPlan, FileProposal, Review, FunctionalAssessment)):
            return replace(response, trace=tuple(BehaviourTrace(identifier, "scripted fixture evidence")
                                                for identifier in identifiers))
        return response
