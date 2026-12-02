import json
import subprocess
import sys
from pathlib import Path

import pytest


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
