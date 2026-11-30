import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.factories.composition import Composition
from tests.controllers.normalization_agent import NormalizationAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestNormalization:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        root = WorkflowFixtures.repository(tmp_path)
        (root / "src/demo/data_classes/value.py").rename(root / "src/demo/legacy.py")
        (root / "tests/data_classes/test_old.py").unlink()
        (root / "tests/test_old.py").write_text(
            "from src.demo.legacy import Value\n\ndef test_existing():\n"
            "    assert isinstance(Value().value, int)\n")
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "-m", "legacy fixture"], cwd=root, check=True)
        return root

    def test_normalization_then_feature_with_real_pytest(self, repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "run"
        job = WorkflowFixtures.job(repository, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, normalization_approved=True, policy=replace(job.policy, source=("src/demo/data_classes/value.py",),
                                         verify=(command,), red=command, timeout=60))
        agent = NormalizationAgent()
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), LocalVerifier(((), 60), SubprocessRunner())).run(job) == "accepted", "\n".join(p.read_text() for p in sorted(output.glob("*-verification.json")))
        assert agent.phases[:6] == ["normalization_design", "normalization_tests", "normalization_preflight",
            "normalization_implementation", "normalization_test_review", "normalization_final_review"]
        assert agent.phases[6:8] == ["specification", "design"]
        assert (output / "baseline/src/demo/legacy.py").exists()
        assert (repository / "src/demo/legacy.py").exists()
        assert not (output / "candidate/src/demo/legacy.py").exists()
        assert not (output / "candidate/tests/test_old.py").exists()
        assert "value: int = 1" in (output / "normalized-baseline/src/demo/data_classes/value.py").read_text()
        assert "value: int = 2" in (output / "candidate/src/demo/data_classes/value.py").read_text()
        assert list(output.glob("*-normalized-manifest.json"))
        assert list(output.glob("*-accepted-manifest.json"))

    @pytest.mark.parametrize("mode", ["leave_legacy", "reviewer_veto", "tester_veto", "cross_role", "protected"])
    def test_unresolved_normalization_prevents_feature(self, repository: Path,
                                                      tmp_path: Path, mode: str) -> None:
        output = tmp_path / "blocked"
        job = WorkflowFixtures.job(repository, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, normalization_approved=True, policy=replace(job.policy, verify=(command,), red=command, timeout=60))
        agent = NormalizationAgent(mode)
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), LocalVerifier(((), 60), SubprocessRunner())).run(job) == "blocked"
        assert "design" not in agent.phases
        assert not list(output.glob("*-normalized-manifest.json"))
        assert not list(output.glob("*-accepted-manifest.json"))
        assert (repository / "src/demo/legacy.py").exists()

    def test_intake_semantic_veto_blocks_feature(self, tmp_path: Path) -> None:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "blocked"
        job = WorkflowFixtures.job(root, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, normalization_approved=True, policy=replace(job.policy, verify=(command,), red=command, timeout=60))
        agent = NormalizationAgent("intake_veto")
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), LocalVerifier(((), 60), SubprocessRunner())).run(job) == "blocked"
        assert agent.phases[0] == "intake_review", "\n".join(p.read_text() for p in sorted(output.glob("*-verification.json")))
        assert "normalization_design" in agent.phases
        assert "design" not in agent.phases

    @pytest.mark.parametrize("legacy", [True, False])
    def test_normalization_waits_for_requester(self, repository: Path, tmp_path: Path, legacy: bool) -> None:
        (tmp_path / "clean").mkdir()
        root = repository if legacy else WorkflowFixtures.repository(tmp_path / "clean")
        output = tmp_path / "approval"
        job = WorkflowFixtures.job(root, output)
        command = (sys.executable, "-m", "pytest", "-q")
        job = replace(job, policy=replace(job.policy, verify=(command,), red=command, timeout=60))
        agent = NormalizationAgent("success" if legacy else "intake_veto")
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), LocalVerifier(((), 60), SubprocessRunner())).run(job) == "approval_required"
        assert agent.phases == ([] if legacy else ["intake_review"]), "\n".join(p.read_text() for p in sorted(output.glob("*-verification.json")))
        assert json.loads((output / "status.json").read_text()) == {"status": "approval_required"}
        approval = json.loads((output / "approval-required.json").read_text())
        assert approval["revision"] == subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        assert "--approve-normalization" in approval["action"]
        assert approval["evidence"]
        assert not (output / "escalation.json").exists()
        assert not list(output.glob("*-normalized-manifest.json"))
        assert not list(output.glob("*-accepted-manifest.json"))
        baseline = output / "baseline"
        candidate = output / "candidate"
        assert tuple(sorted(p.relative_to(baseline) for p in baseline.rglob("*.py"))) == tuple(
            sorted(p.relative_to(candidate) for p in candidate.rglob("*.py")))
        assert all(p.read_bytes() == (candidate / p.relative_to(baseline)).read_bytes()
                   for p in baseline.rglob("*.py"))
