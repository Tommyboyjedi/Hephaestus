import json
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.preflight_audit_agent import PreflightAuditAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestPreflightAudit:
    @pytest.mark.parametrize(("mode", "status", "attempts", "failure"), [
        ("corrected", "accepted", 2, "invalid_fact"),
        ("persistent", "blocked", 2, "invalid_fact"),
        ("integrity", "blocked", 1, "audit_dispute"),
        ("semantic", "blocked", 1, None),
    ])
    def test_preflight_red_facts_do_not_override_independent_veto(
            self, tmp_path: Path, mode: str, status: str, attempts: int, failure: str | None) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = PreflightAuditAgent(mode)
        result = Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output))
        assert result == status
        assert agent.preflights == attempts
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        preflights = [item for item in starts if item["phase"] == "preflight"]
        assert len({item["checkpoint"] for item in preflights}) == 1
        faults = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
        assert [item["kind"] for item in faults] == ([failure] * (attempts if mode != "corrected" else 1)
                                                     if failure else [])
        assert bool(list(output.glob("*-role-veto.json"))) == (mode == "semantic")
        assert bool(list(output.glob("*-accepted-manifest.json"))) == (status == "accepted")
        assert any(item["phase"] == "implementation" for item in starts) == (status == "accepted")
