import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.factories.composition import Composition
from tests.controllers.campaign_smoke_agent import CampaignSmokeAgent


class TestBehaviourCampaign:
    @pytest.mark.parametrize(("mode", "status"), [
        ("recovery", "accepted"),
        ("implementation", "accepted"),
        ("test_lint", "accepted"),
        ("test_lint_split", "accepted"),
        ("qualified_contract", "accepted"),
        ("wrong_contract", "accepted"),
        ("parent_veto", "blocked"),
        ("integrated_veto", "blocked"),
    ])
    def test_default_campaign_with_real_pytest_and_quality(self, tmp_path: Path, mode: str, status: str) -> None:
        examples = Path(__file__).resolve().parents[2] / "examples/smoke"
        root = tmp_path / "smoke"
        shutil.copytree(examples / "project", root)
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
                         "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        output = tmp_path / "run"
        job = Job(root, "HEAD", (examples / "task.md").read_text(), output,
                  Policy.load(examples / "policy.toml"))
        agent = CampaignSmokeAgent(mode)
        result = Composition().build_workflow(agent, LocalVerifier(((), 60), SubprocessRunner())).run(job)
        failure = "\n".join(p.read_text() for p in output.glob("*-failure.json"))
        assert result == status, failure + "\n" + "\n".join(
            p.read_text() for p in sorted(output.glob("*-verification.json"))
            if json.loads(p.read_text())["code"] != 0)
        assert bool(list(output.glob("*-accepted-manifest.json"))) == (status == "accepted")
        assert (output / "candidate/tests/services/test_report.py").read_bytes() == (
            root / "tests/services/test_report.py").read_bytes()
        assert not (root / "src/demo/services/lower_formatter.py").exists()
        records = [json.loads(p.read_text()) for p in sorted(output.glob("*-behaviour-completed.json"))]
        identifiers = [item["behaviour_id"] for item in records]
        if mode in ("recovery", "parent_veto"):
            assert agent.calls.count(("developer", "implementation", "BH-001")) == 2
            assert ("specificator", "behaviour_split", "BH-001") in agent.calls
            assert "BH-001.1" in identifiers and "BH-001" in identifiers
            assert agent.calls.count(("tester", "test_design", "BH-002")) == 2
            assert ("specificator", "behaviour_split", "BH-002") in agent.calls
            assert len(list(output.glob("*-behaviour-rollback.json"))) == 2
            assert "BH-002.1" in identifiers and "BH-002.2" in identifiers
            assert (output / "candidate/tests/services/test_lower_formatter.py").read_bytes().startswith(
                (output / "BH-002-baseline/tests/services/test_lower_formatter.py").read_bytes())
        if mode == "implementation":
            assert agent.calls.count(("developer", "implementation", "BH-001")) == 2
            assert not list(output.glob("*-behaviour-subdivided.json"))
        if mode == "test_lint":
            first = [call for call in agent.calls if call[2] == "BH-001"]
            assert first == [("architect", "design", "BH-001"), ("tester", "test_design", "BH-001"),
                             ("tester", "test_design", "BH-001"), ("reviewer", "preflight", "BH-001"),
                             ("developer", "implementation", "BH-001"), ("tester", "test_review", "BH-001"),
                             ("reviewer", "final_review", "BH-001")]
            failures = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
            assert len(failures) == 1 and failures[0]["kind"] == "invalid_test_artifact"
            assert "F401" in failures[0]["diagnostic"]
        if mode == "test_lint_split":
            first = [call for call in agent.calls if call[2] == "BH-001"]
            assert first == [("architect", "design", "BH-001"), ("tester", "test_design", "BH-001"),
                             ("tester", "test_design", "BH-001"), ("specificator", "behaviour_split", "BH-001"),
                             ("tester", "test_review", "BH-001"), ("reviewer", "final_review", "BH-001")]
            failures = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
            assert len(failures) == 2 and all(f["kind"] == "invalid_test_artifact" for f in failures)
            assert all("F401" in f["diagnostic"] for f in failures)
            assert "BH-001.1" in identifiers and "BH-001.2" in identifiers
            assert len(list(output.glob("*-behaviour-rollback.json"))) == 1
        if mode in ("qualified_contract", "wrong_contract"):
            first = [call for call in agent.calls if call[2] == "BH-001"]
            expected = 2 if mode == "wrong_contract" else 1
            assert first[:expected] == [("architect", "design", "BH-001")] * expected
            assert first[expected] == ("tester", "test_design", "BH-001")
            assert first.count(("developer", "implementation", "BH-001")) == 1
            assert not list(output.glob("*-behaviour-subdivided.json"))
            failures = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
            assert len(failures) == expected - 1
            if failures:
                assert failures[0]["kind"] == "invalid_design_artifact"
                assert failures[0]["role"] == "architect"
        if status == "accepted":
            assert {f"BH-{i:03d}" for i in range(1, 6)} <= set(identifiers)
            assert Composition().compliance().inspect(output / "candidate") == ()
            assert agent.calls[-2:] == [("tester", "test_review", ""), ("reviewer", "final_review", "")]
            assert any(item["red_gate"] and item["red_gate"]["assessment"]["code"] == 0 for item in records)
            assert any(item["red_gate"] and item["red_gate"]["assessment"]["code"] == 1 for item in records)
            assert all(item["green_assessment"] == {"code": 0, "structured": True, "defects": []} for item in records)
            final_selectors = json.loads(max(output.glob("*-green-selectors.json"),
                key=lambda p: int(p.name.split("-", 1)[0])).read_text())
            assert set(final_selectors) == {selector for item in records for selector in item["test_selectors"]}
        elif mode == "parent_veto":
            assert "BH-002" not in identifiers
            assert ("tester", "test_review", "") not in agent.calls
        else:
            assert len(identifiers) == 5
