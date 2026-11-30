from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.quality_failing_verifier import QualityFailingVerifier
from tests.controllers.scripted_agent import ScriptedAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestQualityAcceptance:
    @pytest.mark.parametrize("tool", ["ruff", "mypy", "--cov-fail-under=90", "gitleaks"])
    def test_mandatory_gate_failure_cannot_be_overridden(self, tmp_path: Path, tool: str) -> None:
        repository = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "blocked"
        job = WorkflowFixtures.job(repository, output)
        assert Composition().build_regression_workflow(TracedFixtureAgent(ScriptedAgent()), QualityFailingVerifier(tool)).run(job) == "blocked"
        assert not list(output.glob("*-accepted-manifest.json"))
        assert any("mandatory quality failure" in path.read_text()
                   for path in output.glob("*-verification.json"))
