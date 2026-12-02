import json
import subprocess
import sys
from pathlib import Path

from tests.entrypoints.v2_smoke_runtime_fixture import V2SmokeRuntimeFixture


class TestV2IsolationProbe:
    def test_offline_probe_uses_real_verification_processes_without_pi(self, tmp_path: Path) -> None:
        checkout = Path(__file__).resolve().parents[2]
        revision = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        config, _ = V2SmokeRuntimeFixture().create(tmp_path, "smoke_isolated")
        output = tmp_path / "offline-probe"
        result = subprocess.run([sys.executable, "-m", "tests.entrypoints.v2_isolation_probe",
            "--revision", revision, "--runtime", str(config), "--output", str(output)],
            cwd=checkout, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stdout + result.stderr
        record = json.loads((output / "probe.json").read_text())
        assert record["status"] == "offline_wrapper_pass"
        assert record["pi_invocations"] == 0 and record["live_qualification"] is False
        assert not (output / "run.json").exists()
        assert not list((tmp_path / "jobs").iterdir())
        assert {row["purpose"] for row in (json.loads(line) for line in
                (tmp_path / "wrapper.jsonl").read_text().splitlines())} == {
                    "quality", "verification", "static", "imports"}
