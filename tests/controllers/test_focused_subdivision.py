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
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.services.behaviour_hierarchy import BehaviourHierarchy
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.context_runner import ContextRunner
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.focused_subdivision_agent import FocusedSubdivisionAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestFocusedSubdivision:
    def _request(self, tmp_path: Path, limits: EngineeringLimits) -> RoleRequest:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        output.mkdir()
        composition = Composition(limits)
        policy = replace(WorkflowFixtures.job(root, output).policy, limits=limits)
        spec = BehaviourSpecification((
            Behaviour("BH-001", "existing Value", "read value", "value is 2", ("REQ-001",)),
            Behaviour("BH-002", "existing tests", "run tests", "existing behaviour preserved", ("REQ-001",)),
        ), ())
        tree = BehaviourHierarchy().roots(spec, limits)
        evidence = EvidenceContext("new value", "fixture", policy.source, policy.tests, (), (),
            AuthorityDocuments(), phase="test_design", specification=spec,
            behaviour_tree=tree, active_behaviour=spec.behaviours[0])
        return RoleRequest(Role.TESTER, root, composition.journal_factory(output), evidence,
                           policy, composition.workspace_factory(root, policy))

    def _team(self, agent: FocusedSubdivisionAgent, limits: EngineeringLimits) -> TeamPort:
        return cast(Workflow, Composition(limits).build_regression_workflow(agent, FakeVerifier())).team

    def test_two_rejections_route_directly_to_specificator_and_recurse(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = self._request(tmp_path, limits)
        agent = FocusedSubdivisionAgent()
        team = self._team(agent, limits)
        before = request.workspace.current_manifest()
        result = team.role(request)
        assert isinstance(result, BehaviourSubdivision)
        assert result.parent_id == "BH-001" and result.child_ids == ("BH-001.1", "BH-001.2")
        assert agent.calls == [(Role.TESTER, "BH-001"), (Role.TESTER, "BH-001"), (Role.SPECIFICATOR, "BH-001")]
        assert request.evidence.behaviour_tree is not None
        assert result.tree.nodes[0].behaviour == request.evidence.behaviour_tree.nodes[0].behaviour
        assert result.tree.nodes[1] == request.evidence.behaviour_tree.nodes[1]
        child = result.tree.nodes[2].behaviour
        next_request = replace(request, evidence=replace(request.evidence,
            active_behaviour=child, behaviour_tree=result.tree))
        next_result = team.role(next_request)
        assert isinstance(next_result, BehaviourSubdivision)
        assert next_result.child_ids == ("BH-001.1.1", "BH-001.1.2")
        assert next_result.tree.nodes[3] == result.tree.nodes[3]
        assert agent.calls[-3:] == [(Role.TESTER, "BH-001.1"), (Role.TESTER, "BH-001.1"),
                                    (Role.SPECIFICATOR, "BH-001.1")]
        assert request.workspace.current_manifest() == before
        assert not request.journal.has_escalation()
        assert len(list(request.journal.root.glob("*-behaviour-subdivided.json"))) == 2
        assert not list(request.journal.root.glob("*-accepted-manifest.json"))
        starts = [json.loads(p.read_text()) for p in sorted(request.journal.root.glob("*-role-start.json"))]
        assert len({item["checkpoint"] for item in starts}) == 1

    def test_valid_second_attempt_does_not_subdivide(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = self._request(tmp_path, limits)
        agent = FocusedSubdivisionAgent("corrected")
        assert isinstance(self._team(agent, limits).role(request), FileProposal)
        assert agent.calls == [(Role.TESTER, "BH-001"), (Role.TESTER, "BH-001")]
        assert not list(request.journal.root.glob("*-behaviour-subdivided.json"))

    @pytest.mark.parametrize(("mode", "depth", "specificator_calls", "diagnostic"), [
        ("bad_split", 3, 2, "distinct"),
        ("split", 0, 0, "subdivision budget exhausted"),
        ("authority", 0, 0, "subdivision budget exhausted"),
    ])
    def test_invalid_or_forbidden_recovery_stops(
            self, tmp_path: Path, mode: str, depth: int, specificator_calls: int, diagnostic: str) -> None:
        limits = EngineeringLimits(behaviour_split_depth=depth)
        request = self._request(tmp_path, limits)
        agent = FocusedSubdivisionAgent(mode)
        before = request.workspace.current_manifest()
        with pytest.raises(EngineeringError, match=diagnostic):
            self._team(agent, limits).role(request)
        assert sum(role == Role.SPECIFICATOR for role, _ in agent.calls) == specificator_calls
        assert not list(request.journal.root.glob("*-behaviour-subdivided.json"))
        assert request.workspace.current_manifest() == before

    def test_specificator_gets_its_own_informed_correction(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = self._request(tmp_path, limits)
        agent = FocusedSubdivisionAgent("corrected_split")
        result = self._team(agent, limits).role(request)
        assert isinstance(result, BehaviourSubdivision)
        assert agent.splits == 2

    def test_prevented_unauthorized_proposal_subdivides_without_writes(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = self._request(tmp_path, limits)
        agent = FocusedSubdivisionAgent("authority")
        before = request.workspace.current_manifest()
        result = self._team(agent, limits).role(request)
        assert isinstance(result, BehaviourSubdivision)
        assert agent.calls == [(Role.TESTER, "BH-001"), (Role.TESTER, "BH-001"), (Role.SPECIFICATOR, "BH-001")]
        assert request.workspace.current_manifest() == before
        assert result.failure.kind.value == "authority"

    def test_live_adapter_wire_rejections_share_controller_correction_budget(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        request = self._request(tmp_path, limits)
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
        assert "SUBDIVISION ONLY" in runner.requests[2].stdin
        assert request.workspace.current_manifest() == before
        failures = [json.loads(p.read_text()) for p in sorted(request.journal.root.glob("*-role-failure.json"))]
        assert [f["kind"] for f in failures] == ["invalid_report", "invalid_report"]
        assert [f["correction"] for f in failures] == [0, 1]
        assert not request.journal.has_escalation()
