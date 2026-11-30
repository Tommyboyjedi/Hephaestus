import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.review_fact_fault_agent import ReviewFactFaultAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestReviewFactFaults:
    @pytest.mark.parametrize("kind", [ClaimKind.MISSING_FILE, ClaimKind.NOMINAL_REQUIRED,
                                      ClaimKind.FACTORY_PROHIBITED])
    @pytest.mark.parametrize("persistent", [False, True])
    def test_false_facts_retry_reviewer_not_architect(self, tmp_path: Path,
            kind: ClaimKind, persistent: bool) -> None:
        agent = ReviewFactFaultAgent(kind, persistent)
        output = tmp_path / "run"
        job = replace(WorkflowFixtures.job(WorkflowFixtures.repository(tmp_path), output),
                      normalization_approved=True)
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(job) == (
            "blocked" if persistent else "accepted")
        assert agent.intakes == 2
        assert agent.original.calls[:2] == [Role.REVIEWER, Role.REVIEWER]
        assert not (output / "approval-required.json").exists()
        failures = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
        assert len(failures) == (2 if persistent else 1)
        assert all(item["kind"] == "invalid_fact" for item in failures)
        assert bool(list(output.glob("*-accepted-manifest.json"))) is not persistent

    @pytest.mark.parametrize("kind", [ClaimKind.SEMANTIC, ClaimKind.AUDIT_DISCREPANCY])
    def test_uncertain_or_genuine_veto_is_not_retried(self, tmp_path: Path, kind: ClaimKind) -> None:
        agent = ReviewFactFaultAgent(kind)
        output = tmp_path / "run"
        job = WorkflowFixtures.job(WorkflowFixtures.repository(tmp_path), output)
        status = Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(job)
        assert status == ("approval_required" if kind == ClaimKind.SEMANTIC else "blocked")
        assert agent.intakes == 1
        assert agent.original.calls == [Role.REVIEWER]
        assert not list(output.glob("*-accepted-manifest.json"))
