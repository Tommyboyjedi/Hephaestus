import json
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.specification_fault_agent import SpecificationFaultAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestBehaviourTraceability:
    @pytest.mark.parametrize("phase", ["design", "test_design", "preflight",
                                      "implementation", "test_review", "final_review"])
    @pytest.mark.parametrize("mode", ["missing", "corrected", "trace_patch"])
    def test_every_positive_stage_requires_complete_trace(
            self, tmp_path: Path, phase: str, mode: str) -> None:
        agent = SpecificationFaultAgent(mode, phase)
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        result = Composition().build_regression_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repo, output))
        assert result == ("accepted" if mode != "missing" else "blocked")
        assert agent.attempts == 2
        faults = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
        assert len(faults) == (1 if mode != "missing" else 2)
        assert all(f["phase"] == phase and "Missing behaviour evidence" in f["diagnostic"] for f in faults)
        assert bool(list(output.glob("*-accepted-manifest.json"))) == (mode != "missing")
        assert bool(list(output.glob("*-trace-assembled.json"))) == (mode == "trace_patch")

    @pytest.mark.parametrize("mode", ["unknown", "duplicate_trace", "challenge"])
    def test_bad_trace_or_material_omission_cannot_progress(self, tmp_path: Path, mode: str) -> None:
        output = tmp_path / "run"
        agent = SpecificationFaultAgent(mode, "test_design")
        repo = WorkflowFixtures.repository(tmp_path)
        assert Composition().build_regression_workflow(agent, FakeVerifier()).run(
            WorkflowFixtures.job(repo, output)) == "blocked"
        assert agent.attempts == (1 if mode == "challenge" else 2)
        assert not list(output.glob("*-developer-output.json"))
        assert not list(output.glob("*-accepted-manifest.json"))
        assert not (output / "candidate/tests/data_classes/test_value.py").exists()

    def test_decomposed_implementation_requires_collective_coverage(self, tmp_path: Path) -> None:
        agent = SpecificationFaultAgent("step_missing", "implementation_step")
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        assert Composition().build_regression_workflow(agent, FakeVerifier()).run(
            WorkflowFixtures.job(repo, output)) == "blocked"
        assert agent.attempts >= 2
        assert any("Implementation steps do not cover" in p.read_text()
                   for p in output.glob("*-rejected.json"))
        assert not list(output.glob("*-accepted-manifest.json"))
