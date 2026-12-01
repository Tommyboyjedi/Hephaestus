import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.controllers.workflow import Workflow
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.test_assessment import TestAssessment as Assessment
from hephaestus.data_classes.reports.test_case import TestCase as LogicCase
from hephaestus.data_classes.reports.test_logic import TestLogic as FunctionalLogic
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.focused_tests import FocusedTests
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.services.test_scaffold import TestScaffold
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.context_runner import ContextRunner
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.focused_request_fixture import FocusedRequestFixture


class TestOracleWire:
    def _team(self, tmp_path: Path, runner: ContextRunner) -> TeamPort:
        limits = EngineeringLimits()
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path), PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))))
        return cast(Workflow, Composition(limits).build_workflow(agent, FakeVerifier())).team

    def _request(self, tmp_path: Path) -> RoleRequest:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        evidence = replace(request.evidence, phase="test_functional",
                           approved_source_paths=("src/demo/data_classes/next_value.py",))
        request = replace(request, evidence=evidence)
        logic = FunctionalLogic((LogicCase("value", "from demo.data_classes.next_value import NextValue\n"
                                          "assert NextValue().value == 2"),))
        selectors = FocusedTests().apply(request, TestScaffold().assemble(request, logic))
        red = RedAssessment(1, True, (), ((selectors[0] + ":test_bh_001", "failure"),
            ("tests/data_classes/test_old.py::TestOld::test_existing:test_existing", "pass")))
        return replace(request, role=Role.REVIEWER, evidence=replace(evidence, phase="oracle_review",
            test_selectors=selectors, red_gate=RedGateEvidence(red, (1,), True)))

    @pytest.mark.parametrize("passed", [True, False])
    def test_controller_binds_decision_and_preserves_veto(self, tmp_path: Path, passed: bool) -> None:
        request = self._request(tmp_path)
        reason = "test_bh_001: " + ("expected value matches" if passed else "expected value is incorrect")
        runner = ContextRunner((json.dumps({"correct_expectations": passed, "relevant_to_behaviour": True,
                                           "can_execute_after_implementation": True, "reason": reason}),))
        team = self._team(tmp_path, runner)
        before = request.workspace.current_manifest()
        result = team.role(request)
        assert isinstance(result, Assessment) and result.verdict == ("pass" if passed else "fail")
        assert result.trace[0].id == "BH-001"
        assert result.findings == (() if passed else (reason,))
        system = runner.requests[0].argv[runner.requests[0].argv.index("--system-prompt") + 1]
        assert "Do not reject solely" in system and '"correct_expectations":true' in system
        assert '"oracle_facts"' in runner.requests[0].stdin
        assert "missing_approved_sources" in runner.requests[0].stdin
        assert "NextValue().value == 2" in runner.requests[0].stdin
        assert request.workspace.current_manifest() == before
        if not passed:
            with pytest.raises(EngineeringError, match="Valid veto remains binding"):
                team.role(request)
            assert len(runner.requests) == 1

    @pytest.mark.parametrize("report", [
        '{"verdict":"fail","findings":[{"reason":"missing"}],"evidence":"missing source"}',
        '{"correct_expectations":"true","relevant_to_behaviour":true,"can_execute_after_implementation":true,"reason":"x"}',
        '{"correct_expectations":false,"relevant_to_behaviour":true,"can_execute_after_implementation":true,"reason":"wrong"}',
    ])
    def test_invalid_decision_never_approves_or_subdivides(self, tmp_path: Path, report: str) -> None:
        request = self._request(tmp_path)
        runner = ContextRunner((report, report))
        with pytest.raises(EngineeringError):
            self._team(tmp_path, runner).role(request)
        assert len(runner.requests) == 2
        assert not list(request.journal.root.glob("*-behaviour-subdivided.json"))
        assert not list(request.journal.root.glob("*-role-veto.json"))

    def test_missing_structured_red_blocks_before_agent(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        request = replace(request, evidence=replace(request.evidence, red_gate=None))
        runner = ContextRunner(("{}",))
        with pytest.raises(EngineeringError, match="accepted structured red"):
            self._team(tmp_path, runner).role(request)
        assert not runner.requests
