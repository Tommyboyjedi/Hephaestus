import json
import shutil
import subprocess
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.factories.composition import Composition
from tests.controllers.smoke_agent import SmokeAgent


class TestSmokeWorkflow:
    def test_new_polymorphic_implementation_passes_all_real_gates(self, tmp_path: Path) -> None:
        examples = Path(__file__).resolve().parents[2] / "examples/smoke"
        root = tmp_path / "smoke"
        shutil.copytree(examples / "project", root)
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
                         "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        output = tmp_path / "run"
        job = Job(root, "HEAD", (examples / "task.md").read_text(), output,
                  Policy.load(examples / "policy.toml"))
        result = Composition().build_workflow(SmokeAgent(),
            LocalVerifier(((), 60), SubprocessRunner())).run(job)
        logs = "\n".join(path.read_text() for path in sorted(output.glob("*-verification.json")))
        assert result == "accepted", logs
        assert "1 failed" in logs
        assert "Required test coverage of 90% reached" in logs
        assert Composition().compliance().inspect(output / "candidate") == ()
        registry = json.loads((output / "candidate/architecture.json").read_text())
        assert any(item["implementation"] == "services.lower_formatter.LowerFormatter"
                   for item in registry["bindings"])
        assert not (root / "src/demo/services/lower_formatter.py").exists()
        assert list(output.glob("*-accepted-manifest.json"))
