import hashlib
import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from tests.entrypoints.v2_smoke_runtime_fixture import V2SmokeRuntimeFixture


class V2SmokeReportFixture:
    def campaigns(self, root: Path) -> tuple[Path, ...]:
        checkout = Path(__file__).resolve().parents[2]
        revision = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        config, working = V2SmokeRuntimeFixture().create(root, "smoke_success")
        runs = []
        for index in range(3):
            output = root / f"run-{index}"
            result = subprocess.run([sys.executable, str(checkout / "scripts/run_v2_smoke.py"),
                "--revision", revision, "--output", str(output), "--execute-live", "--runtime", str(config),
                "--pi-working-directory", str(working)], cwd=checkout, capture_output=True, text=True, check=False)
            assert result.returncode == 0, result.stdout + result.stderr
            runs.append(output)
        return tuple(runs)

    def simulate(self, root: Path, campaigns: tuple[Path, ...]) -> tuple[Path, ...]:
        # Test-only copies of real offline stub evidence. Set spaced synthetic clocks
        # so second-resolution RackAI correlation is exercised deterministically.
        runs, observations = [], []
        for index, original in enumerate(campaigns):
            run = root / f"fixture-{index}"
            shutil.copytree(original, run)
            runs.append(run)
            base = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=index * 1000)
            journal = run / "journal"
            for name in ("invocation", "metrics"):
                for path in journal.glob(f"*-v2-pi-{name}.json"):
                    item = json.loads(path.read_text())
                    start = base + timedelta(seconds=10 * item["call"])
                    item["started_at_utc"] = start.isoformat()
                    if name == "metrics":
                        item["finished_at_utc"] = (start + timedelta(seconds=5)).isoformat()
                        item["elapsed_seconds"] = 5.0
                        observations.append({
                            "invocation_id": f"synthetic-{index}-{item['call']}",
                            "started_at_utc": (start + timedelta(seconds=1)).isoformat(),
                            "finished_at_utc": (start + timedelta(seconds=4)).isoformat(),
                            "service": "maxi-brain", "model": "qwen3.6-35b-a3b",
                            "state": "completed", "offered_tools": 0, "prompt_tokens": 100,
                            "completion_tokens": 30, "reasoning_tokens": 10, "generation_seconds": 2.0})
                    path.write_text(json.dumps(item))
            path = run / "status.json"
            status = json.loads(path.read_text())
            status.update(started_at_utc=base.isoformat(),
                          finished_at_utc=(base + timedelta(seconds=200)).isoformat(), elapsed_seconds=200.0)
            path.write_text(json.dumps(status))
        raw = root / "synthetic-raw.json"
        raw.write_text(json.dumps(observations))
        (root / "telemetry.json").write_text(json.dumps({
            "schema": "hephaestus/rackai-observations/v1", "source": "rackai_server",
            "raw_sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
            "complete_scope": True, "observations": observations}))
        return tuple(runs)

    def report(self, runs: tuple[Path, ...], telemetry: Path | None = None) -> subprocess.CompletedProcess[str]:
        checkout = Path(__file__).resolve().parents[2]
        command = [sys.executable, str(checkout / "scripts/summarize_v2_smoke.py")]
        for run in runs:
            command.extend(("--run", str(run)))
        if telemetry is not None:
            command.extend(("--telemetry", str(telemetry), "--raw", str(telemetry.parent / "synthetic-raw.json")))
        return subprocess.run(command, cwd=checkout, capture_output=True, text=True, check=False)
