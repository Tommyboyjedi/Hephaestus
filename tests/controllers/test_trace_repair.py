import json
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.trace_repair_agent import TraceRepairAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestTraceRepair:
    @pytest.mark.parametrize(("mode", "status", "assembled"), [
        ("complete", "accepted", True), ("replacement", "accepted", False),
        ("missing", "blocked", False), ("duplicate", "blocked", False),
        ("foreign", "blocked", False), ("overwrite", "blocked", False),
        ("blank", "blocked", False), ("unsolicited", "blocked", False),
        ("unauthorized", "blocked", True),
    ])
    def test_missing_trace_repair_preserves_artifact_and_all_authority(
            self, tmp_path: Path, mode: str, status: str, assembled: bool) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = TraceRepairAgent(mode)
        result = Composition().build_regression_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(root, output))
        assert result == status
        assert agent.attempts == 2
        records = list(output.glob("*-trace-assembled.json"))
        assert bool(records) == assembled
        if assembled:
            record = json.loads(records[0].read_text())
            assert record["added_ids"] == ["BH-010", "BH-011"]
            assert record["role"] == "tester"
            prior = next(json.loads(p.read_text()) for p in sorted(output.glob("*-tester-output.json")))
            final = record["report"]
            assert final["trace"][:9] == prior["trace"]
            assert final["files"] == prior["files"]
            assert final["description"] == prior["description"]
            assert len(final["trace"]) == 11
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        tests = [item for item in starts if item["phase"] == "test_design"]
        assert tests[0]["checkpoint"] == tests[1]["checkpoint"]
        assert bool(list(output.glob("*-accepted-manifest.json"))) == (status == "accepted")
        assert (output / "candidate/tests/data_classes/test_old.py").read_bytes() == (
            root / "tests/data_classes/test_old.py").read_bytes()
        if status == "blocked":
            assert not (output / "candidate/tests/data_classes/test_value.py").exists()
            assert not any(item["phase"] == "preflight" for item in starts)
        if mode == "unauthorized":
            assert any(json.loads(p.read_text())["kind"] == "authority"
                       for p in output.glob("*-role-failure.json"))
