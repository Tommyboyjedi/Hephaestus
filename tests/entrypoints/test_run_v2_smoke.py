import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition


class TestRunV2Smoke:
    def _invoke(self, output: Path, mode: str = "prepare") -> subprocess.CompletedProcess[str]:
        checkout = Path(__file__).resolve().parents[2]
        revision = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        command = [sys.executable, str(checkout / "scripts/run_v2_smoke.py"),
                   "--revision", "invalid" if mode == "revision" else revision,
                   "--output", str(output)]
        if mode == "live_without_runtime":
            command.append("--execute-live")
        return subprocess.run(command, cwd=checkout, capture_output=True, text=True, check=False)

    def test_preparation_uses_pinned_original_fixture_and_never_invokes_pi(self, tmp_path: Path) -> None:
        output = tmp_path / "run"
        result = self._invoke(output)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["status"] == "prepared"
        record = json.loads((output / "run.json").read_text())
        assert record["fixture_tree"] == "9d00fba71b5ce7ae4add3b5efae20208dea12efc"
        assert record["live_requested"] is False
        checkout = Path(__file__).resolve().parents[2]
        assert (output / "fixture/task.md").read_bytes() == (checkout / "examples/smoke/task.md").read_bytes()
        assert (output / "fixture/policy.toml").read_bytes() == (checkout / "examples/smoke/policy.toml").read_bytes()
        assert not list((output / "journal").iterdir())
        assert not (output / "fixture/project/.git").exists()
        assert not (output / "status.json").exists()
        assert self._invoke(output).returncode == 2

    @pytest.mark.parametrize("mode", ["revision", "live_without_runtime"])
    def test_invalid_authority_cannot_create_a_candidate(self, tmp_path: Path, mode: str) -> None:
        output = tmp_path / "run"
        result = self._invoke(output, mode)
        assert result.returncode == 2
        assert json.loads(result.stderr)["status"] == "blocked"
        assert not output.exists()

    def _runtime(self, root: Path, mode: str) -> tuple[Path, Path]:
        working, agent = root / "working", root / "agent"
        working.mkdir()
        agent.mkdir()
        extension = root / "extension.ts"
        extension.write_text("// offline process fixture only\n")
        digest = hashlib.sha256(extension.read_bytes()).hexdigest()
        stub = Path(__file__).resolve().parents[1] / "adapters/v2_pi_stub.py"
        prefix = [sys.executable, str(stub), mode]
        verifier = [sys.executable, "-c", "import os,sys; os.execvp(sys.argv[1], sys.argv[1:])"]
        config = root / "runtime.toml"
        values = {"provider": "rackai", "model": "maxi-brain", "pi": "pi",
                  "agent_dir": str(agent), "provider_extension": str(extension),
                  "provider_extension_sha256": "0" * 64 if mode == "smoke_bad_digest" else digest,
                  "pi_prefix": prefix, "verify_prefix": verifier, "confirmed_shared_bridge": True}
        config.write_text("\n".join(f"{key} = {json.dumps(value)}" for key, value in values.items()))
        return config, working

    @pytest.mark.parametrize("mode", ["smoke_success", "smoke_veto", "smoke_failure",
                                      "smoke_malformed", "smoke_bad_digest"])
    def test_original_task_through_actual_entrypoint_and_subprocess(self, tmp_path: Path, mode: str) -> None:
        output = tmp_path / "run"
        config, working = self._runtime(tmp_path, mode)
        checkout = Path(__file__).resolve().parents[2]
        revision = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        result = subprocess.run([sys.executable, str(checkout / "scripts/run_v2_smoke.py"),
            "--revision", revision, "--output", str(output), "--execute-live", "--runtime", str(config),
            "--pi-working-directory", str(working)], cwd=checkout, capture_output=True, text=True, check=False)
        success, veto = mode == "smoke_success", mode == "smoke_veto"
        assert result.returncode == (0 if success else 1 if veto else 2), result.stdout + result.stderr
        status = json.loads((output / "status.json").read_text())
        assert status["status"] == ("accepted" if success else "blocked" if veto else "aborted")
        assert status["live_qualification"] is False
        assert status["actual_model"] is None and status["tokens"] is None
        journal, candidate = output / "journal", output / "fixture/project"
        accepted = list(journal.glob("*-v2-accepted-manifest.json"))
        assert len(accepted) == int(success) == status["accepted_manifest_count"]
        assert Composition().inventory.scan(candidate).fingerprint == status["manifest"]
        assert status["rollback_verified"] is (None if success else True)
        metrics = [json.loads(path.read_text()) for path in journal.glob("*-v2-pi-metrics.json")]
        metrics.sort(key=lambda item: item["call"])
        expected = 0 if mode == "smoke_bad_digest" else 14 if success or veto else 10
        assert status["reasoning_calls"] == status["metrics_records"] == len(metrics) == expected
        assert [item["call"] for item in metrics] == list(range(1, expected + 1))
        assert (candidate / "tests/services/test_report.py").read_bytes() == (
            checkout / "examples/smoke/project/tests/services/test_report.py").read_bytes()
        if success:
            assert json.loads(accepted[0].read_text())["verified_behaviours"] == ["BH-001", "BH-002", "BH-003"]
            assert Composition().audit(candidate) == ()
            tests = (candidate / "tests/services/test_lower_formatter.py").read_text()
            assert "find_spec" in tests and "module_from_spec" not in tests
            assert tests.count("def test_") == 4
        else:
            assert status["manifest"] == json.loads((output / "run.json").read_text())["baseline"]
            assert not (candidate / "src/demo/services/lower_formatter.py").exists()
        if mode == "smoke_bad_digest":
            assert not list(journal.iterdir())
            assert "SHA256" in status["diagnostic"]
        elif mode == "smoke_failure":
            assert metrics[-1]["status"] == "execution_failed"
        elif mode == "smoke_malformed":
            assert "JSON" in status["diagnostic"]
