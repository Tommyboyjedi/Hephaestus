"""Report three original V2 campaigns without invoking PI or promoting any candidate."""

import argparse
import hashlib
import json
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from v2_rack_observation import V2RackObservation
from v2_rack_telemetry import V2RackTelemetry
from v2_smoke_evidence_reader import V2SmokeEvidenceReader
from v2_smoke_pin import V2SmokePin
from v2_smoke_run import V2SmokeRun

from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition


class SummarizeV2Smoke:
    @staticmethod
    def main() -> int:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--run", type=Path, action="append", required=True)
        parser.add_argument("--telemetry", type=Path)
        parser.add_argument("--raw", type=Path)
        args = parser.parse_args()
        try:
            if len(args.run) != 3 or (args.telemetry is None) != (args.raw is None):
                raise ValueError("Exactly three run directories and either both telemetry files or neither")
            return SummarizeV2Smoke().run(tuple(args.run), (args.telemetry, args.raw))
        except (EngineeringError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            print(json.dumps({"status": "invalid_evidence", "diagnostic": str(error)}), file=sys.stderr)
            return 2

    def run(self, paths: tuple[Path, ...], evidence: tuple[Path | None, Path | None]) -> int:
        reader = V2SmokeEvidenceReader()
        runs = tuple(sorted((reader.read(path) for path in paths), key=lambda item: item.started))
        if (len({item.root for item in runs}) != 3 or any(a.finished > b.started for a, b in pairwise(runs))
                or len({(item.revision, item.baseline, item.task_sha256, item.policy_sha256) for item in runs}) != 1
                or len({item.runtime_sha256 for item in runs if item.runtime_sha256}) > 1):
            raise ValueError("Benchmark requires three distinct sequential runs with identical pinned inputs")
        self.verify_pin(runs[0])
        telemetry, raw = evidence
        matched: tuple[tuple[V2RackObservation, ...], ...] = ((), (), ())
        issues = []
        if telemetry is not None and raw is not None:
            if any(path.resolve().is_relative_to(run.root) for path in (telemetry, raw) for run in runs):
                raise ValueError("RackAI evidence must be external to campaign directories")
            try:
                observations = V2RackTelemetry().read(telemetry, raw)
                matched = V2RackTelemetry().correlate(runs, observations)
            except (OSError, ValueError, KeyError, TypeError) as error:
                issues.append(str(error))
        else:
            issues.append("Independent RackAI export not supplied")
        rows = [json.loads(self.report(run, calls)) for run, calls in zip(runs, matched, strict=True)]
        complete = not issues and all(row["telemetry_verified"] for row in rows)
        accepted = sum(run.accepted for run in runs)
        qualified = accepted == 3 and complete
        report = {"status": "original_benchmark_evidence_pass" if qualified else "not_qualified",
                  "revision": runs[0].revision, "accepted": accepted, "runs": rows,
                  "reached_developer": sum(row["reached_developer"] for row in rows),
                  "telemetry_issues": issues, "telemetry_complete": complete,
                  "correlation_method": "unique time-window match; one-second timestamp tolerance",
                  "total_calls": sum(len(run.calls) for run in runs),
                  "elapsed_seconds": sum(run.elapsed for run in runs),
                  "prompt_tokens": sum(row["prompt_tokens"] for row in rows) if complete else None,
                  "completion_tokens": sum(row["completion_tokens"] for row in rows) if complete else None,
                  "total_tokens": sum(row["prompt_tokens"] + row["completion_tokens"] for row in rows)
                  if complete else None,
                  "pr6_reference": {"accepted": 0, "calls": 16, "prompt_tokens": 89927,
                                    "completion_tokens": 10943, "elapsed_seconds": 169.589},
                  "v2_release_qualified": False,
                  "operator_review_required": True,
                  "source_authenticity_verified": False}
        print(json.dumps(report, indent=2))
        return 0 if qualified else 1

    def verify_pin(self, run: V2SmokeRun) -> None:
        checkout = Path(__file__).resolve().parents[1]
        _, tree = V2SmokePin().pin(checkout, run.revision)
        with TemporaryDirectory(prefix="v2-report-pin-") as directory:
            fixture = Path(directory)
            V2SmokePin().export(checkout, (tree, fixture))
            actual = Composition().inventory.scan(fixture / "project").fingerprint
            hashes = tuple(hashlib.sha256((fixture / name).read_bytes()).hexdigest()
                           for name in ("task.md", "policy.toml"))
            if (actual, *hashes) != (run.baseline, run.task_sha256, run.policy_sha256):
                raise ValueError("V2 report inputs differ from the original committed benchmark")

    def report(self, run: V2SmokeRun, observations: tuple[V2RackObservation, ...]) -> str:
        complete = bool(run.calls) and len(observations) == len(run.calls) and all(
            item.service == "maxi-brain" and item.model == "qwen3.6-35b-a3b" and item.state == "completed"
            and item.offered_tools == 0 and item.prompt_tokens is not None and item.completion_tokens is not None
            for item in observations)
        calls = []
        for index, call in enumerate(run.calls):
            row = observations[index] if index < len(observations) else None
            calls.append({"call": call.number, "commission": call.kind, "role": call.role, "pi_status": call.status,
                          "pi_seconds": call.elapsed, "commission_sha256": call.commission_sha256,
                          "invocation_id": row.invocation_id if row else None,
                          "service": row.service if row else None, "actual_model": row.model if row else None,
                          "rackai_state": row.state if row else None, "offered_tools": row.offered_tools if row else None,
                          "prompt_tokens": row.prompt_tokens if row else None,
                          "completion_tokens": row.completion_tokens if row else None,
                          "reasoning_tokens": row.reasoning_tokens if row else None,
                          "rackai_seconds": (row.finished - row.started).total_seconds() if row else None,
                          "generation_tokens_per_second": row.completion_tokens / row.generation_seconds
                          if row and row.completion_tokens is not None and row.generation_seconds is not None else None})
        return json.dumps({"directory": str(run.root), "status": run.status, "diagnostic": run.diagnostic,
                           "accepted": run.accepted, "rollback_verified": run.rollback_verified,
                           "verified_behaviours": run.behaviours, "elapsed_seconds": run.elapsed,
                           "reached_developer": any(call.kind == "implementation" for call in run.calls),
                           "telemetry_verified": complete, "calls": calls,
                           "prompt_tokens": sum(item.prompt_tokens or 0 for item in observations) if complete else None,
                           "completion_tokens": sum(item.completion_tokens or 0 for item in observations) if complete else None})


if __name__ == "__main__":
    raise SystemExit(SummarizeV2Smoke.main())
