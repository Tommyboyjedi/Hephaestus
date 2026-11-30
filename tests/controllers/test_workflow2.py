import json
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from tests.controllers.consulting_agent import ConsultingAgent
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.functional_veto_agent import FunctionalVetoAgent
from tests.controllers.long_evidence_verifier import LongEvidenceVerifier
from tests.controllers.mutating_verifier import MutatingVerifier
from tests.controllers.policy_aware_agent import PolicyAwareAgent
from tests.controllers.preflight_rejecting_agent import PreflightRejectingAgent
from tests.controllers.scripted_agent import ScriptedAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestWorkflow2:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    @pytest.mark.parametrize(("scenario", "status", "reason"), [
        ("clarify", "accepted", ""),
        ("material_change", "blocked", "reuse approved interface"),
        ("loop", "blocked", "Consultation budget exhausted"),
        ("invalid_advice", "blocked", "Invalid consultation response"),
    ])
    def test_controlled_consultation(self, repository: Path, tmp_path: Path,
                                     scenario: str, status: str, reason: str) -> None:
        agent = ConsultingAgent(scenario)
        output = tmp_path / "consult"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == status
        assert agent.calls.count(Role.ARCHITECT) >= 2
        assert (output / "candidate/tests/data_classes/test_old.py").read_text() == "from src.demo.data_classes.value import Value\n\n\nclass TestOld:\n    def test_existing(self) -> None:\n        assert isinstance(Value().value, int)\n"
        if status == "blocked":
            assert reason in (output / "escalation.json").read_text()
            assert not list(output.glob("*-accepted-manifest.json"))
        else:
            assert not (output / "escalation.json").exists()

    def test_preflight_has_veto(self, repository: Path, tmp_path: Path) -> None:
        agent = PreflightRejectingAgent()
        output = tmp_path / "preflight"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert Role.DEVELOPER not in agent.calls
        report = json.loads((output / "escalation.json").read_text())
        assert report["source"] == "reviewer"
        assert report["target"] == "operator"
        assert "incorrect red test" in str(report)

    def test_verification_cannot_mutate_tracked_inputs(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "mutation"
        result = Composition().build_regression_workflow(TracedFixtureAgent(agent), MutatingVerifier()).run(WorkflowFixtures.job(repository, output))
        assert result == "blocked"
        assert not agent.calls
        assert "Verifier modified tracked inputs" in (output / "escalation.json").read_text()
        assert (repository / "tests/data_classes/test_old.py").read_text() == "from src.demo.data_classes.value import Value\n\n\nclass TestOld:\n    def test_existing(self) -> None:\n        assert isinstance(Value().value, int)\n"

    @pytest.mark.parametrize("excessive", [False, True])
    def test_review_evidence_is_not_silently_truncated(self,
            repository: Path, tmp_path: Path, excessive: bool) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "evidence"
        status = Composition().build_regression_workflow(TracedFixtureAgent(agent), LongEvidenceVerifier(excessive)).run(WorkflowFixtures.job(repository, output))
        if excessive:
            assert status == "blocked"
            assert Role.DEVELOPER not in agent.calls
            assert "exceeds review budget" in (output / "escalation.json").read_text()
        else:
            assert status == "accepted"
            assert "actual failure at start" in agent.review_prompt

    @pytest.mark.parametrize("exists", [False, True])
    def test_operator_policy_reaches_every_role(self, repository: Path, tmp_path: Path, exists: bool) -> None:
        if exists:
            (repository / "src/policy.md").write_text("project-specific invariant")
            subprocess.run(["git", "add", "."], cwd=repository, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "commit", "-m", "authority"], cwd=repository, check=True)
        output = tmp_path / "authority"
        assignment = WorkflowFixtures.job(repository, output)
        assignment = replace(assignment, policy=replace(assignment.policy, authority=("src/policy.md",)))
        agent = PolicyAwareAgent()
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(assignment) == (
            "accepted" if exists else "blocked")
        if exists:
            assert len(agent.calls) == 8
        else:
            assert not agent.calls
            assert "Missing approved authority document" in (output / "escalation.json").read_text()

    def test_tester_can_veto_green_verification_and_reviewer(self,
            repository: Path, tmp_path: Path) -> None:
        agent = FunctionalVetoAgent()
        output = tmp_path / "test-veto"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.TESTER) == 2
        assert list(output.glob("*-candidate-repeat.json"))
        assert len(list(output.glob("*-role-veto.json"))) == 1
        assert "unmet edge case" in (output / "escalation.json").read_text()
        assert not list(output.glob("*-accepted-manifest.json"))
