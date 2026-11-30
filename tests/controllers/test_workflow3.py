from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.engineering_veto_agent import EngineeringVetoAgent
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.scope_violating_agent import ScopeViolatingAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestWorkflow3:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    def test_developer_cannot_expand_architectural_scope(self, repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "scope"
        assert Composition().build_regression_workflow(TracedFixtureAgent(ScopeViolatingAgent()), FakeVerifier()).run(
            WorkflowFixtures.job(repository, output)) == "blocked"
        assert not (output / "candidate/src/unapproved.py").exists()
        assert "outside approved architectural scope" in (output / "escalation.json").read_text()

    def test_engineering_rules_cannot_be_overridden_by_green_suite(self,
            repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "engineering-veto"
        assert Composition().build_regression_workflow(TracedFixtureAgent(EngineeringVetoAgent()), FakeVerifier()).run(
            WorkflowFixtures.job(repository, output)) == "blocked"
        assert not list(output.glob("*-accepted-manifest.json"))
