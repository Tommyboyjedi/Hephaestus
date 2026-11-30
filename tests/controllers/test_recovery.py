import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.recovery_agent import RecoveryAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestRecovery:
    @pytest.mark.parametrize("mode", ["architect", "proactive", "bound_recovery"])
    def test_real_decomposition_preserves_original_acceptance(self, tmp_path: Path, mode: str) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        job = WorkflowFixtures.job(root, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, policy=replace(job.policy, verify=(command,), red=command, timeout=60))
        agent = RecoveryAgent(mode)
        result = Composition().build_regression_workflow(TracedFixtureAgent(agent), LocalVerifier(((), 60), SubprocessRunner())).run(job)
        logs = "\n".join(path.read_text() for path in sorted(output.glob("*-verification.json")))
        assert result == "accepted", logs
        assert agent.phases.count("implementation_step") == 2
        assert agent.phases.count("recovery_diagnosis") == int(mode != "proactive")
        assert agent.phases.count("recovery_preflight") == int(mode != "proactive")
        assert len(list(output.glob("*-implementation-step.json"))) == 2
        frozen = json.loads(next(output.glob("*-behaviour-specification.json")).read_text())
        indexed = json.loads(next(output.glob("*-request-index.json")).read_text())
        for path in output.glob("*-input.json"):
            item = json.loads(path.read_text())
            if item["phase"] not in ("intake_review", "specification"):
                assert item["specification"] == frozen
                assert item["request_index"] == indexed["spans"]
        final = next(json.loads(p.read_text()) for p in output.glob("*-reviewer-input.json")
                     if json.loads(p.read_text())["phase"] == "final_review")
        assert final["test_trace"] and final["developer_trace"]
        assert bool(list(output.glob("*-scope-bound.json"))) == (mode == "bound_recovery")
        assert "label: str = 'ready'" in (output / "candidate/src/demo/data_classes/value.py").read_text()
        assert "value: int = 1" in (root / "src/demo/data_classes/value.py").read_text()
        assert "label" not in (root / "src/demo/data_classes/value.py").read_text()
        assert "getattr(Value(), 'label', '') == 'ready'" in (
            output / "candidate/tests/data_classes/test_value.py").read_text()
        assert list(output.glob("*-accepted-manifest.json"))
        assert Composition().compliance().inspect(output / "candidate") == ()

    @pytest.mark.parametrize("mode", ["developer", "tester"])
    def test_targeted_recovery(self, tmp_path: Path, mode: str) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = RecoveryAgent(mode)
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output)) == "accepted"
        assert agent.phases.count("recovery_diagnosis") == 1
        assert agent.phases.count("recovery_preflight") == 1
        assert agent.phases.count("recovery_test_design") == int(mode == "tester")
        assert "recovery_design" not in agent.phases
        assert (output / "candidate/tests/data_classes/test_value.py").exists()

    @pytest.mark.parametrize("mode", ["scope", "weaken", "step_scope", "preflight_veto",
                                     "technical", "requester", "persistent", "frozen"])
    def test_recovery_is_bounded_and_fail_closed(self, tmp_path: Path, mode: str) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = RecoveryAgent(mode)
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output)) == "blocked"
        assert agent.phases.count("recovery_diagnosis") == 1
        assert agent.phases.count("implementation_step") <= 4
        assert not list(output.glob("*-accepted-manifest.json"))
        assert json.loads((output / "status.json").read_text()) == {"status": "blocked"}
        assert (output / "escalation.json").exists()
        assert not (output / "candidate/src/demo/data_classes/other.py").exists()
        assert "value: int = 1" in (root / "src/demo/data_classes/value.py").read_text()
