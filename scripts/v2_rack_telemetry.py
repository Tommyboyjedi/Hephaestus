import hashlib
import json
import math
from datetime import timedelta
from pathlib import Path

from v2_rack_observation import V2RackObservation
from v2_smoke_evidence_reader import V2SmokeEvidenceReader
from v2_smoke_run import V2SmokeRun


class V2RackTelemetry:
    def read(self, export: Path, raw: Path) -> tuple[V2RackObservation, ...]:
        export, raw = export.resolve(strict=True), raw.resolve(strict=True)
        if export == raw or not export.is_file() or not raw.is_file():
            raise ValueError("Independent raw RackAI evidence and normalized export are required")
        data = json.loads(export.read_text())
        with raw.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if (data["schema"] != "hephaestus/rackai-observations/v1"
                or data["raw_sha256"] != digest or data["complete_scope"] is not True
                or data["source"] != "rackai_server"):
            raise ValueError("RackAI export is incomplete or raw evidence digest does not match")
        observations = []
        for row in data["observations"]:
            started, finished = (V2SmokeEvidenceReader.timestamp(row[key])
                                 for key in ("started_at_utc", "finished_at_utc"))
            identity = row["invocation_id"]
            if not isinstance(identity, str) or not identity.strip() or started > finished:
                raise ValueError("Invalid RackAI observation identity or timing")
            counts = tuple(row[key] for key in ("offered_tools", "prompt_tokens", "completion_tokens",
                                               "reasoning_tokens"))
            if any(value is not None and (type(value) is not int or value < 0) for value in counts):
                raise ValueError("Invalid RackAI usage measurement")
            tools, prompt, completion, reasoning = counts
            generation = row["generation_seconds"]
            if generation is not None and (type(generation) not in (int, float)
                                           or not math.isfinite(generation) or generation <= 0):
                raise ValueError("Invalid RackAI generation timing")
            if reasoning is not None and completion is not None and reasoning > completion:
                raise ValueError("Reasoning tokens must be included in completion tokens")
            observations.append(V2RackObservation(identity, started, finished, row["service"], row["model"],
                                                  row["state"], tools, prompt, completion, reasoning, generation))
        if len({item.invocation_id for item in observations}) != len(observations):
            raise ValueError("Duplicate RackAI invocation identity")
        return tuple(sorted(observations, key=lambda item: item.started))

    def correlate(self, runs: tuple[V2SmokeRun, ...], observations: tuple[V2RackObservation, ...]
                  ) -> tuple[tuple[V2RackObservation, ...], ...]:
        # Server history timestamps can have one-second resolution. Allow one second
        # on each boundary, but never silently resolve an ambiguous match by order.
        tolerance = timedelta(seconds=1)
        used: set[str] = set()
        matched = []
        for run in runs:
            rows = []
            for call in run.calls:
                candidates = tuple(item for item in observations
                                   if call.started - tolerance <= item.started <= item.finished <= call.finished + tolerance)
                if len(candidates) != 1 or candidates[0].invocation_id in used:
                    raise ValueError("Missing, ambiguous or reused RackAI match for " + str(run.root) + " call " + str(call.number))
                row = candidates[0]
                used.add(row.invocation_id)
                rows.append(row)
            matched.append(tuple(rows))
        if len(used) != len(observations):
            raise ValueError("Unmatched RackAI invocations in declared benchmark scope")
        return tuple(matched)
