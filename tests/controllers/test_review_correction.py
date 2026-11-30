import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.review_correction_agent import ReviewCorrectionAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestReviewCorrection:
    @pytest.mark.parametrize("phase", ["intake_review", "preflight", "final_review"])
    def test_corrected_report_preserves_assignment(self, tmp_path: Path, phase: str) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = ReviewCorrectionAgent("correct", phase)
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output)) == "accepted"
        assert agent.phases.count(phase) == 2
        assert agent.phases.count("implementation") == 1
        assert "normalization_design" not in agent.phases
        assert not (output / "approval-required.json").exists()
        assert len(list(output.glob("*-review-report-rejected.json"))) == 1
        reports = [json.loads(path.read_text()) for path in output.glob("*-reviewer-output.json")]
        assert any(report.get("findings") == ["Positive observation about a test"] for report in reports)
        assert list(output.glob("*-accepted-manifest.json"))

    @pytest.mark.parametrize("preapproval", [False, True])
    def test_persistent_contradiction_blocks_without_normalizing(self, tmp_path: Path, preapproval: bool) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "blocked"
        job = replace(WorkflowFixtures.job(root, output), normalization_approved=preapproval)
        agent = ReviewCorrectionAgent("persistent")
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(job) == "blocked"
        assert agent.phases == ["intake_review", "intake_review"]
        assert not (output / "approval-required.json").exists()
        assert "Review report correction exhausted" in (output / "escalation.json").read_text()
        assert len(list(output.glob("*-review-report-rejected.json"))) == 2
        assert not list(output.glob("*-accepted-manifest.json"))

    def test_reinspection_can_reject_and_request_approval(self, tmp_path: Path) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "approval"
        agent = ReviewCorrectionAgent("reject")
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output)) == "approval_required"
        assert agent.phases == ["intake_review", "intake_review"]
        assert (output / "approval-required.json").exists()
        assert not list(output.glob("*-accepted-manifest.json"))

    def test_false_check_is_contradictory_even_without_findings(self, tmp_path: Path) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        agent = ReviewCorrectionAgent("false_check")
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(
            WorkflowFixtures.job(root, output)) == "accepted"
        assert "all required checks must be true" in next(
            output.glob("*-review-report-rejected.json")).read_text()
