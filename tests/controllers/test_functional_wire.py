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
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.context_runner import ContextRunner
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.focused_request_fixture import FocusedRequestFixture


class TestFunctionalWire:
    def _team(self, tmp_path: Path, runner: ContextRunner) -> TeamPort:
        limits = EngineeringLimits()
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path), PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))))
        return cast(Workflow, Composition(limits).build_workflow(agent, FakeVerifier())).team

    def test_real_adapter_schema_and_correction(self, tmp_path: Path) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        request = replace(request, evidence=replace(request.evidence, phase="test_functional",
            approved_source_paths=("src/demo/data_classes/next_value.py",)))
        body = "from demo.data_classes.next_value import NextValue\nassert NextValue().value == 2"
        runner = ContextRunner(("not JSON", json.dumps({"tests": [{"description": "value", "body": body}]})))
        before = request.workspace.current_manifest()
        commission = self._team(tmp_path, runner).commission(request)
        assert isinstance(commission.response, FileProposal)
        assert commission.rejections == 1
        assert commission.response.trace[0].id == "BH-001"
        assert len(runner.requests) == 2
        assert "strict JSON" in runner.requests[1].stdin
        assert '"prior_rejections": 1' in runner.requests[1].stdin or '"prior_rejections":1' in runner.requests[1].stdin
        system = runner.requests[1].argv[runner.requests[1].argv.index("--system-prompt") + 1]
        assert '{"tests":' in system
        assert request.workspace.current_manifest() == before
        assert not list(request.journal.root.glob("*-behaviour-subdivided.json"))
        assert list(request.journal.root.glob("*-controller-assembled-report.json"))

    @pytest.mark.parametrize("report", [
        "not JSON",
        '{"tests":[{"description":"helper","body":"def helper():\\n    pass\\nassert True"}]}',
        '{"rationale":"legacy","files":[{"path":"tests/data_classes/test_next_value.py","content":"pass"}]}',
        '{"tests":[{"description":"case","body":"assert True","trace":"BH-001"}]}',
    ])
    def test_mechanical_exhaustion_never_subdivides(self, tmp_path: Path, report: str) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        request = replace(request, evidence=replace(request.evidence, phase="test_functional",
            approved_source_paths=("src/demo/data_classes/next_value.py",)))
        runner = ContextRunner((report, report))
        before = request.workspace.current_manifest()
        with pytest.raises(EngineeringError):
            self._team(tmp_path, runner).role(request)
        assert len(runner.requests) == 2
        assert request.workspace.current_manifest() == before
        assert request.journal.has_escalation()
        assert not list(request.journal.root.glob("*-behaviour-subdivided.json"))
        failures = [json.loads(p.read_text()) for p in request.journal.root.glob("*-role-failure.json")]
        assert len(failures) == 2 and all(failure["kind"] == "mechanical_submission" for failure in failures)
