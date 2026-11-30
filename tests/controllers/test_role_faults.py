import json
from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.report_fault_agent import ReportFaultAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestRoleFaults:
    @pytest.mark.parametrize("role", list(Role))
    @pytest.mark.parametrize("persistent", [False, True])
    def test_invalid_authority_recommissions_only_same_role(
            self, tmp_path: Path, role: Role, persistent: bool) -> None:
        agent = ReportFaultAgent(role, persistent)
        output = tmp_path / "run"
        job = WorkflowFixtures.job(WorkflowFixtures.repository(tmp_path), output)
        result = Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(job)
        assert result == ("blocked" if persistent else "accepted")
        failures = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
        assert len(failures) == (2 if persistent else 1)
        assert all(item["kind"] == "authority" and item["role"] == role.value for item in failures)
        assert not list(output.glob("*-handover.json"))
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        index = next(i for i, item in enumerate(starts) if item["role"] == role.value)
        assert starts[index]["checkpoint"] == starts[index + 1]["checkpoint"]
        assert starts[index]["phase"] == starts[index + 1]["phase"]
        assert bool(list(output.glob("*-accepted-manifest.json"))) is not persistent

    def test_total_role_budget_cannot_reset_on_report_correction(self, tmp_path: Path) -> None:
        agent = ReportFaultAgent(Role.REVIEWER)
        output = tmp_path / "budget"
        job = WorkflowFixtures.job(WorkflowFixtures.repository(tmp_path), output)
        result = Composition(EngineeringLimits(role_invocations=1)).build_regression_workflow(
            TracedFixtureAgent(agent), FakeVerifier()).run(job)
        assert result == "blocked"
        assert agent.attempts == 1
        assert len(list(output.glob("*-role-start.json"))) == 1
        assert "budget exhausted" in (output / "escalation.json").read_text()
        assert not list(output.glob("*-accepted-manifest.json"))
