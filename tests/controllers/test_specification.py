import json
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
        ("wrong_role", 2, "blocked"), ("ambiguous", 1, "blocked"),
        ("corrected", 2, "accepted"),
    ])
    def test_specification_is_mandatory_and_corrected_by_same_role(
            self, tmp_path: Path, mode: str, attempts: int, status: str) -> None:
        agent = SpecificationFaultAgent(mode)
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        result = Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repo, output))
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
