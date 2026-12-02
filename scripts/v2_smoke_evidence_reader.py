import hashlib
import json
import math
import re
from dataclasses import asdict
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path

from v2_obligation_evidence_reader import V2ObligationEvidenceReader
from v2_smoke_call import V2SmokeCall
from v2_smoke_run import V2SmokeRun

from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.factories.composition import Composition


class V2SmokeEvidenceReader:
    def read(self, root: Path) -> V2SmokeRun:
        root = root.resolve(strict=True)
        run = json.loads((root / "run.json").read_text())
        status = json.loads((root / "status.json").read_text())
        runtime_path = root / "runtime.json"
        runtime = json.loads(runtime_path.read_text()) if runtime_path.is_file() else {}
        journal = root / "journal"
        if (run["fixture_tree"] != "9d00fba71b5ce7ae4add3b5efae20208dea12efc"
                or run["live_requested"] is not True or status["live_qualification"] is not False
                or status["status"] not in ("accepted", "blocked", "aborted")):
            raise ValueError("Not an original V2 smoke execution: " + str(root))
        for filename, key in (("task.md", "task_sha256"), ("policy.toml", "policy_sha256")):
            if hashlib.sha256((root / "fixture" / filename).read_bytes()).hexdigest() != run[key]:
                raise ValueError("V2 smoke input changed: " + filename)
        started, finished = (self.timestamp(status[key]) for key in ("started_at_utc", "finished_at_utc"))
        elapsed = status["elapsed_seconds"]
        if started > finished or type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Invalid run timing")
        calls = self.calls(journal)
        if (len(calls) != status["reasoning_calls"] or len(calls) != status["metrics_records"]
                or any(call.started < started or call.finished > finished for call in calls)
                or any(a.finished > b.started for a, b in pairwise(calls))):
            raise ValueError("V2 smoke call evidence does not close")
        inventory = Composition().inventory
        candidate = inventory.scan(root / "fixture/project")
        accepted = tuple(journal.glob("*-v2-accepted-manifest.json"))
        baseline_path = journal / "campaign-baseline"
        baseline = inventory.scan(baseline_path) if baseline_path.is_dir() else None
        if baseline is not None and baseline.fingerprint != run["baseline"]:
            raise ValueError("V2 smoke baseline evidence changed")
        if candidate.fingerprint != status["manifest"] or len(accepted) != status["accepted_manifest_count"]:
            raise ValueError("V2 smoke candidate or acceptance evidence changed")
        behaviours: tuple[str, ...] = ()
        if status["status"] == "accepted":
            if (len(accepted) != 1 or baseline is None or not calls or calls[-1].kind != "campaign_review"
                    or any(call.status != "process_returned" for call in calls)):
                raise ValueError("V2 smoke missing acceptance evidence")
            if ({entry.path for entry in candidate.entries if not baseline.contains(entry.path)}
                    != {"src/demo/services/lower_formatter.py", "tests/services/test_lower_formatter.py"}
                    or any(candidate.get(entry.path) != entry.digest for entry in baseline.entries if entry.path != "architecture.json")):
                raise ValueError("V2 smoke accepted candidate exceeds original benchmark authority")
            record = json.loads(accepted[0].read_text())
            if (record["fingerprint"] != candidate.fingerprint or record["original_baseline"] != run["baseline"]
                    or record["delivery_baseline"] != run["baseline"]
                    or record["task_digest"] != run["task_sha256"]
                    or record["manifest"] != json.loads(json.dumps(asdict(candidate)))
                    or tuple(record["closed_obligations"]) != V2ObligationEvidenceReader().verify(journal, candidate.fingerprint)
                    or not record["quality_evidence"]):
                raise ValueError("V2 smoke acceptance manifest does not close")
            for name in record["quality_evidence"]:
                if Path(name).name != name or not name.endswith("-v2-integrated-quality.json"):
                    raise ValueError("Invalid quality evidence reference")
                quality = json.loads((journal / name).read_text())
                if quality["candidate"] != candidate.fingerprint or quality["result"]["code"] != 0:
                    raise ValueError("V2 smoke accepted quality evidence does not close")
            behaviours = tuple(record["verified_behaviours"])
            if (not behaviours or len(behaviours) != len(set(behaviours))
                    or set(behaviours) != set(record["closed_root_behaviours"]) | set(record["subdivision_children"])):
                raise ValueError("V2 smoke behaviour evidence does not close")
        elif accepted or status["rollback_verified"] is not (candidate.fingerprint == run["baseline"]):
            raise ValueError("V2 smoke inconsistent rejected candidate evidence")
        if calls and (runtime.get("provider") != "rackai" or runtime.get("configured_model") != "maxi-brain"):
            raise ValueError("V2 smoke missing runtime provenance")
        return V2SmokeRun(root, run["revision"], run["baseline"], run["task_sha256"], run["policy_sha256"],
                          runtime.get("runtime_sha256", ""), started, finished, elapsed, status["status"],
                          status["diagnostic"], bool(accepted), status["rollback_verified"], behaviours, calls)
    def calls(self, journal: Path) -> tuple[V2SmokeCall, ...]:
        invocations = [json.loads(p.read_text()) for p in journal.glob("*-v2-pi-invocation.json")]
        metrics = [json.loads(p.read_text()) for p in journal.glob("*-v2-pi-metrics.json")]
        invocations.sort(key=lambda row: row["call"])
        metrics.sort(key=lambda row: row["call"])
        if len(invocations) != len(metrics):
            raise ValueError("Missing PI invocation or metrics record")
        calls = []
        for index, (invocation, metric) in enumerate(zip(invocations, metrics, strict=True), 1):
            keys = ("call", "kind", "provider", "configured_model", "started_at_utc",
                    "commission_sha256", "system_sha256", "input_bytes")
            if (any(invocation[key] != metric[key] for key in keys) or type(metric["call"]) is not int
                    or metric["call"] != index or metric["provider"] != "rackai"
                    or metric["configured_model"] != "maxi-brain"
                    or metric["status"] not in ("process_returned", "execution_failed", "timeout")
                    or not re.fullmatch(r"[a-f0-9]{64}", metric["commission_sha256"])):
                raise ValueError("Inconsistent PI invocation evidence")
            for key, digest in (("commission", "commission_sha256"), ("system", "system_sha256")):
                if hashlib.sha256(invocation[key].encode()).hexdigest() != metric[digest]:
                    raise ValueError("PI invocation content digest changed")
            started, finished = (self.timestamp(metric[key]) for key in ("started_at_utc", "finished_at_utc"))
            elapsed = metric["elapsed_seconds"]
            if started > finished or type(elapsed) not in (float, int) or not math.isfinite(elapsed) or elapsed < 0:
                raise ValueError("Invalid PI call timing")
            calls.append(V2SmokeCall(index, V2ReasoningKind(metric["kind"]).value, started, finished,
                                     elapsed, metric["status"], metric["commission_sha256"]))
        return tuple(calls)
    @staticmethod
    def timestamp(value: str) -> datetime:
        result = datetime.fromisoformat(value)
        if result.utcoffset() != timedelta(0):
            raise ValueError("Telemetry timestamps must be explicit UTC")
        return result
