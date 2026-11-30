import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.fixed_verifier import FixedVerifier
from tests.controllers.intake_challenge_agent import IntakeChallengeAgent


class TestIntakeChallenge:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        root = tmp_path / "smoke"
        examples = Path(__file__).resolve().parents[2] / "examples/smoke"
        shutil.copytree(examples / "project", root)
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
                         "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        return root

    def _job(self, root: Path, output: Path) -> Job:
        examples = Path(__file__).resolve().parents[2] / "examples/smoke"
        return Job(root, "HEAD", (examples / "task.md").read_text(), output,
                   Policy.load(examples / "policy.toml"))

    def test_false_rejection_on_unmodified_smoke_can_be_reconsidered(self, repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "run"
        agent = IntakeChallengeAgent("corrected")
        job = self._job(repository, output)
        result = Composition().build_workflow(agent,
            LocalVerifier(((), 60), SubprocessRunner())).run(job)
        assert result == "accepted", "\n".join(p.read_text() for p in output.glob("*-failure.json"))
        assert agent.phases[:4] == ["intake_review", "intake_challenge", "intake_review", "design"]
        assert not (output / "approval-required.json").exists()
        assert list(output.glob("*-accepted-manifest.json"))
        reports = [json.loads(p.read_text()) for p in output.glob("*-architect-output.json")]
        assert any(report.get("assessment") == "disputed" for report in reports)
        assert not (repository / "src/demo/services/lower_formatter.py").exists()

    @pytest.mark.parametrize("mode", ["persistent", "audit_discrepancy", "bad_quote", "bad_path"])
    def test_disputed_or_unverifiable_rejection_blocks_even_with_preapproval(
            self, repository: Path, tmp_path: Path, mode: str) -> None:
        output = tmp_path / "blocked"
        agent = IntakeChallengeAgent(mode)
        job = replace(self._job(repository, output), normalization_approved=True)
        result = Composition().build_workflow(agent, FixedVerifier(0)).run(job)
        assert result == "blocked"
        assert agent.phases.count("intake_review") == (2 if mode == "persistent" else 1)
        assert agent.phases.count("intake_challenge") == (2 if mode == "persistent" else 1)
        assert "design" not in agent.phases and "normalization_design" not in agent.phases
        assert not (output / "approval-required.json").exists()
        assert not list(output.glob("*-accepted-manifest.json"))
        assert (output / "escalation.json").exists()
        assert (output / "baseline/architecture.json").read_bytes() == (
            output / "candidate/architecture.json").read_bytes()

    def test_typed_challenge_wire_schema(self) -> None:
        codec = ReportCodec(PayloadParser())
        report = codec.decode('{"assessment":"disputed","reason":"evidence",'
                              '"citations":[{"path":"file.py","excerpt":"class A:"}]}')
        assert isinstance(report, IntakeChallenge)
        assert report.citations[0].excerpt == "class A:"
        for raw in ('{"assessment":"disputed","reason":"x","citations":[]}',
                    '{"assessment":"disputed","reason":false,"citations":[{}]}',
                    '{"assessment":"disputed","reason":"x","citations":[{"path":"a","excerpt":3}]}'):
            with pytest.raises(EngineeringError, match="Invalid intake challenge"):
                codec.decode(raw)
