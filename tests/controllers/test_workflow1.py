import json
import sys
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from tests.controllers.failure_agent import FailureAgent
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.fixed_verifier import FixedVerifier
from tests.controllers.rejecting_agent import RejectingAgent
from tests.controllers.scripted_agent import ScriptedAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestWorkflow1:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    def test_complete_workflow(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "output"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "accepted"
        assert agent.calls == [Role.REVIEWER, Role.SPECIFICATOR, Role.ARCHITECT, Role.TESTER, Role.REVIEWER,
                               Role.DEVELOPER, Role.TESTER, Role.REVIEWER]
        assert "-    value: int = 1" in agent.review_prompt
        assert "+    value: int = 2" in agent.review_prompt
        assert "value: int = 2" in (output / "candidate/src/demo/data_classes/value.py").read_text()
        assert "value: int = 1" in (repository / "src/demo/data_classes/value.py").read_text()

    def test_rejected_test_edits_are_bounded(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent(bad=True)
        output = tmp_path / "output"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.DEVELOPER) == 2
        assert agent.calls.count(Role.REVIEWER) == 2
        assert (output / "candidate/tests/data_classes/test_old.py").read_text() == "from src.demo.data_classes.value import Value\n\n\nclass TestOld:\n    def test_existing(self) -> None:\n        assert isinstance(Value().value, int)\n"

    def test_real_pytest_red_to_green(self, repository: Path, tmp_path: Path) -> None:
        command = (sys.executable, "-m", "pytest", "-q")
        policy = Policy(("src/*",), ("tests/*",), (), (command,), command, (1,), ("src/demo/data_classes/value.py:Value",), 2, 60)
        output = tmp_path / "real-run"
        outcome = Composition().build_regression_workflow(TracedFixtureAgent(ScriptedAgent()), LocalVerifier(((), 60), SubprocessRunner())).run(
            Job(repository, "HEAD", "new value", output, policy))
        logs = [p.read_text() for p in sorted(output.glob("*-verification.json"))]
        assert outcome == "accepted", "\n".join(logs)
        assert any("1 failed" in log for log in logs)
        assert any("2 passed" in log for log in logs)

    def test_green_suite_cannot_override_reviewer(self, repository: Path, tmp_path: Path) -> None:
        agent = RejectingAgent()
        output = tmp_path / "rejected"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.REVIEWER) == 4
        assert list(output.glob("*-candidate-repeat.json"))
        assert len(list(output.glob("*-role-veto.json"))) == 1
        assert not list(output.glob("*-accepted-manifest.json"))

    @pytest.mark.parametrize(("code", "roles", "message"), [
        (1, [], "Baseline verification failed"),
        (0, [Role.REVIEWER, Role.SPECIFICATOR, Role.ARCHITECT, Role.TESTER, Role.REVIEWER], "New tests did not produce expected red result"),
    ])
    def test_verification_gates_stop_before_development(self,
            repository: Path, tmp_path: Path, code: int, roles: list[Role], message: str) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "blocked"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FixedVerifier(code)).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls == roles
        assert json.loads((output / "status.json").read_text()) == {"status": "blocked"}
        assert message in next(output.glob("*-failure.json")).read_text()
        assert not list(output.glob("*-accepted-manifest.json"))
        assert "value: int = 1" in (repository / "src/demo/data_classes/value.py").read_text()

    @pytest.mark.parametrize(("role", "message"), [
        (Role.ARCHITECT, "Architect did not produce design"),
        (Role.DEVELOPER, "Developer reported a blocker"),
    ])
    def test_blockers_are_durable(self, repository: Path, tmp_path: Path, role: Role, message: str) -> None:
        agent = FailureAgent(role)
        output = tmp_path / "blocked"
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls[-1] == role
        assert message in next(output.glob("*-failure.json")).read_text()
        assert not list(output.glob("*-accepted-manifest.json"))
