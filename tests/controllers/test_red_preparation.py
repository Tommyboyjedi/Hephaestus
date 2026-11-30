import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.factories.composition import Composition
from tests.controllers.red_fault_agent import RedFaultAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestRedPreparation:
    @pytest.mark.parametrize(("mode", "diagnostic"), [
        ("import", "non-assertion failure: ModuleNotFoundError"),
        ("collection", "collection, setup or teardown error"),
        ("green", "No new behavioural assertion failure"),
        ("exception", "non-assertion failure: ValueError"),
    ])
    @pytest.mark.parametrize("persistent", [False, True])
    def test_invalid_red_is_corrected_before_preflight(self, tmp_path: Path, mode: str,
                                                      diagnostic: str, persistent: bool) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        job = WorkflowFixtures.job(root, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, policy=replace(job.policy, verify=(command,), red=command, timeout=60))
        agent = RedFaultAgent(mode, persistent)
        result = Composition().build_regression_workflow(TracedFixtureAgent(agent),
            LocalVerifier(((), 60), SubprocessRunner())).run(job)
        assert result == ("blocked" if persistent else "accepted"), (output / "status.json").read_text()
        assert agent.attempts == 2
        faults = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-failure.json"))]
        assert len(faults) == (2 if persistent else 1)
        assert all(f["kind"] == "invalid_test_artifact" and f["role"] == "tester"
                   and diagnostic in f["diagnostic"] for f in faults)
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        phases = [item["phase"] for item in starts]
        assert phases[:5] == ["intake_review", "specification", "design", "test_design", "test_design"]
        assert starts[3]["checkpoint"] == starts[4]["checkpoint"]
        assert len(list(output.glob("*-red-xml.json"))) == 2
        assert (output / "candidate/tests/data_classes/test_old.py").read_bytes() == (
            root / "tests/data_classes/test_old.py").read_bytes()
        if persistent:
            assert "preflight" not in phases and "implementation" not in phases
            assert not (output / "candidate/tests/data_classes/test_value.py").exists()
            assert not list(output.glob("*-accepted-manifest.json"))
        else:
            assert phases[5] == "preflight"
            assert list(output.glob("*-accepted-manifest.json"))
            final = next(json.loads(p.read_text()) for p in output.glob("*-reviewer-input.json")
                         if json.loads(p.read_text())["phase"] == "preflight")
            assert final["rejected_tests"] is None
            assert final["report_correction"] == ""
