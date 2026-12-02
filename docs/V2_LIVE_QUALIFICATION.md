# Hephaestus V2 live qualification

## Before live execution

Use the exact CI-qualified PR #7 commit in a dedicated Sidecar checkout and editable
Python 3.14 venv. Run both mandatory on-host gates. Use the existing operator-owned PI
and verification isolation wrappers and approved RackAI extension; confirm the actual
provider/model identifier is rackai / maxi-brain and the server profile resolves to
qwen3.6-35b-a3b. Do not edit the fixture, prompt, tests, acceptance policy, runtime
or RackAI to get a passing result. Verify wrapper and extension dependencies, network
egress, zero offered tools and synchronized UTC clocks. No direct backend calls.
Do not start inference until operator permission and the Shared Bridge are available.

### Sidecar verification view contract (slice 26)

The approved Sidecar wrapper accepts only `jobs/<job>/verification-view`. In the
separate operator runtime TOML explicitly set:

    verification_jobs_root = "/home/tomp/Hephaestus/jobs"

Use the existing canonical directory (not a symlink); do not change the wrapper.
The allocator creates a fresh private job directory for every quality, structured
pytest, static analyzer and provisional import-normalization invocation, copies
the pinned candidate, verifies its manifest, and cleans only its own job directory.
The canonical candidate and all evidence must remain outside that jobs root.
The PI working directory may be a separate approved agent-view under the same jobs
root. Without the explicit setting the existing journal-local CI layout is retained.
Do not retry in another layout after wrapper rejection.

Before live inference, qualify all four view purposes against the actual unchanged
wrapper. Verify writable JUnit output, genuine assertion red and subsequent green,
Ruff import fixing limited to the provisional copy, Ruff/mypy JSON diagnostics,
mandatory quality commands, protected original bytes, cleanup and denied network
egress. CI's path-checking subprocess stub tests layout only, not OS isolation.
Keep these offline probe results separate from the three live benchmark runs.

Run the test-only probe with the operator runtime containing the unchanged verify
wrapper and jobs root (no PI configuration or Shared Bridge confirmation required):

    python -m tests.entrypoints.v2_isolation_probe \
      --revision "$(git rev-parse HEAD)" \
      --runtime /absolute/operator/runtime.toml \
      --output /absolute/evidence/offline-wrapper-probe

The probe exports the pinned fixture and drives the actual V2 campaign with the
existing deterministic in-process test reasoning fixture; it does not invoke PI.
It exercises all four verification paths, baseline quality, assertion red and green,
and final acceptance using the real wrapper. The output is deliberately not a live
benchmark run (no run.json and no PI metrics); review the journal, probe.json,
original bytes, cleanup, wrapper mount policy and denied egress independently.
Passing this probe is necessary on Sidecar but not sufficient proof of isolation
or real-model capability.

For each of three sequential attempts, use a unique new external output path:

    python scripts/run_v2_smoke.py --revision "$(git rev-parse HEAD)" \
      --output /absolute/evidence/run-1 \
      --runtime /absolute/operator/runtime.toml \
      --pi-working-directory /absolute/operator/isolated-working \
      --execute-live

Use run-2 and run-3 for the next attempts; retain all three results, including failures.
No retries, candidate repair, fixture edits or cherry-picked runs. A blocked or aborted
candidate is not accepted. The command without --execute-live only prepares the fixture.
Record wrapper/relay and extension hashes before/after, confirm the checkout is clean,
and keep raw artifacts private (prompts and response content may be sensitive).

## External RackAI evidence

Collect the complete independently observed RackAI invocation history for the isolated
benchmark caller during the three campaign windows. Use the existing server history,
reservation/profile records, request/response metadata and backend usage; do not infer
actual model, tools or tokens from the PI configuration. Keep a read-only raw export
outside the campaign directories; record the original log paths, collection method,
caller identity, reservation IDs, clock alignment and any retention gaps. RackAI
model-interaction diagnostics, if already available, are reservation-scoped and must
be collected before release. Do not enable a new capture mode or change the runtime
without approval. Preserve unexpected, failed and unmatched invocations rather than
dropping them. If a field is missing, use null for optional measurements.

Create a separate normalized JSON file derived from this raw evidence:

    {
      "schema": "hephaestus/rackai-observations/v1",
      "source": "rackai_server",
      "raw_sha256": "<sha256 of raw export file>",
      "complete_scope": true,
      "observations": [
        {
          "invocation_id": "<unique actual RackAI invocation ID>",
          "started_at_utc": "<ISO 8601 UTC timestamp>",
          "finished_at_utc": "<ISO 8601 UTC timestamp>",
          "service": "maxi-brain",
          "model": "qwen3.6-35b-a3b",
          "state": "completed",
          "offered_tools": null,
          "prompt_tokens": null,
          "completion_tokens": null,
          "reasoning_tokens": null,
          "generation_seconds": null
        }
      ]
    }

The example values are schema examples, not observations. Set complete_scope only
after confirming the entire scoped history is present. Use actual nonnegative counts;
reasoning_tokens, if reported, is a subset of completion_tokens, not an additional
charge. generation_seconds is measured generation-only time, not total wall time;
otherwise leave it null. If offered tools or required usage cannot be established,
qualification must remain incomplete. Preserve raw evidence and document any
format mapping or extraction script. The normalizer is an operator-side task because
the deployed log/history format and retention are not verified from GitHub.

## Report

    python scripts/summarize_v2_smoke.py \
      --run /absolute/evidence/run-1 --run /absolute/evidence/run-2 \
      --run /absolute/evidence/run-3 \
      --telemetry /absolute/evidence/observations.json \
      --raw /absolute/evidence/rackai-raw.json

The reporter verifies committed fixture hashes, three sequential distinct directories,
candidate and acceptance manifests, call evidence, independent raw file digest,
one-to-one UTC matching (one-second tolerance for server timestamp resolution),
and scope closure. It refuses to guess ambiguous matches. Without telemetry it
reports local results but never passes the original benchmark evidence gate.
Exit 0 means 3/3 accepted with matching reported model, zero tools and measured
prompt/completion tokens; exit 1 means not qualified, exit 2 invalid local evidence.
A digest does not authenticate a log or prove the normalized values were correctly
extracted. Review the raw source and audit the mapping independently, including request
sizes/IDs and reservation ownership where available. The reporter explicitly leaves
release qualification false. A distinct second fixture must pass before any release
decision. Report all three attempts, including actual timings and token usage; compare
PR #6 costs only alongside stage reach and completed behaviours.
