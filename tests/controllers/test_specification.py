import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.specification_fault_agent import SpecificationFaultAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestSpecification:
    @pytest.mark.parametrize(("mode", "attempts", "status"), [
        ("empty", 2, "blocked"), ("duplicate", 2, "blocked"),
        ("duplicate_behaviour", 2, "blocked"), ("fabricated_constraint", 2, "blocked"),
        ("blank", 2, "blocked"), ("fabricated", 2, "blocked"),
        ("missing_refs", 2, "blocked"), ("duplicate_constraint", 2, "blocked"),
        ("wrong_role", 2, "blocked"), ("ambiguous", 1, "blocked"),
        ("corrected", 2, "accepted"),
    ])
    def test_specification_is_mandatory_and_corrected_by_same_role(
            self, tmp_path: Path, mode: str, attempts: int, status: str) -> None:
        agent = SpecificationFaultAgent(mode)
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        result = Composition().build_regression_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repo, output))
        assert result == status
        assert agent.attempts == attempts
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        assert [item["role"] for item in starts[:1 + attempts]] == [
            "reviewer", *(["specificator"] * attempts)]
        assert len({item["checkpoint"] for item in starts[:1 + attempts]}) == 1
        specs = list(output.glob("*-behaviour-specification.json"))
        if status == "blocked":
            assert not specs and len(starts) == 1 + attempts
            assert not list(output.glob("*-accepted-manifest.json"))
            assert (output / "candidate/src/demo/data_classes/value.py").read_bytes() == (
                repo / "src/demo/data_classes/value.py").read_bytes()
        else:
            assert len(specs) == 1
            frozen = json.loads(specs[0].read_text())
            assert len(frozen["behaviours"]) == 2
            for path in output.glob("*-input.json"):
                evidence = json.loads(path.read_text())
                if evidence["phase"] != "intake_review":
                    assert evidence["task"] == "new value"
                if evidence["phase"] not in ("intake_review", "specification"):
                    assert evidence["specification"] == frozen
            assert list(output.glob("*-accepted-manifest.json"))
        if mode == "ambiguous":
            assert "Which new value" in (output / "escalation.json").read_text()

    @pytest.mark.parametrize("mode", ["uncovered", "multi_corrected"])
    def test_all_request_spans_and_all_diagnostics(self, tmp_path: Path, mode: str) -> None:
        repo = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        job = replace(WorkflowFixtures.job(repo, output), task="new value\nDo not change existing tests.\n")
        agent = SpecificationFaultAgent(mode)
        status = Composition().build_regression_workflow(agent, FakeVerifier()).run(job)
        assert status == ("accepted" if mode == "multi_corrected" else "blocked")
        assert agent.attempts == 2
        indexed = json.loads(next(output.glob("*-request-index.json")).read_text())
        assert indexed["task"] == job.task
        assert indexed["spans"] == [{"id": "REQ-001", "text": "new value\n", "coverage_required": True},
                                    {"id": "REQ-002", "text": "Do not change existing tests.\n",
                                     "coverage_required": True}]
        diagnostics = [json.loads(p.read_text())["diagnostic"] for p in output.glob("*-role-failure.json")]
        assert any("Unaccounted request spans: REQ-002" in message for message in diagnostics)
        if mode == "multi_corrected":
            assert len(diagnostics) == 1
            assert "BH-001: unknown request references: REQ-999" in diagnostics[0]
            assert "BH-002: duplicate request references" in diagnostics[0]
            assert "constraint_refs: unknown request references: REQ-998" in diagnostics[0]
            spec = json.loads(next(output.glob("*-behaviour-specification.json")).read_text())
            assert spec["constraint_refs"] == ["REQ-002"]
            for path in output.glob("*-input.json"):
                evidence = json.loads(path.read_text())
                if evidence["phase"] != "intake_review":
                    assert evidence["request_index"] == indexed["spans"]
        else:
            assert not list(output.glob("*-behaviour-specification.json"))
            assert not list(output.glob("*-architect-output.json"))
            assert not list(output.glob("*-accepted-manifest.json"))
