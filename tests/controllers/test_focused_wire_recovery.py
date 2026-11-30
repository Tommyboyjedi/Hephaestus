import json
from pathlib import Path
from typing import cast

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.controllers.workflow import Workflow
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.context_runner import ContextRunner
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.focused_request_fixture import FocusedRequestFixture


class TestFocusedWireRecovery:
    def test_live_adapter_wire_rejections_share_controller_correction_budget(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = FocusedRequestFixture().request(tmp_path, limits)
        children = json.dumps({"behaviours": [
            {"id": "BH-001", "given": "value", "when": "construct", "then": "value exists", "request_refs": ["REQ-001"]},
            {"id": "BH-002", "given": "value", "when": "read", "then": "value is 2", "request_refs": ["REQ-001"]},
        ], "constraint_refs": []})
        runner = ContextRunner(("not JSON", "[]", children))
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path), PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))))
        team = cast(Workflow, Composition(limits).build_workflow(agent, FakeVerifier())).team
        before = request.workspace.current_manifest()
        result = team.role(request)
        assert isinstance(result, BehaviourSubdivision)
        assert result.failure.correction == 1
        assert len(runner.requests) == 3
        assert "strict JSON" in runner.requests[1].stdin
        subdivision = runner.requests[2]
        system = subdivision.argv[subdivision.argv.index("--system-prompt") + 1]
        assert "SUBDIVISION ONLY" in system
        assert "SUBDIVISION ONLY" not in subdivision.stdin
        assert '"active_behaviour"' in subdivision.stdin
        assert '"parent_request_spans"' in subdivision.stdin
        assert request.workspace.current_manifest() == before
        failures = [json.loads(p.read_text()) for p in sorted(request.journal.root.glob("*-role-failure.json"))]
        assert [f["kind"] for f in failures] == ["invalid_report", "invalid_report"]
        assert [f["correction"] for f in failures] == [0, 1]
        assert not request.journal.has_escalation()
