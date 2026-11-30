# Initial Sidecar deployment evidence

**Status: installed and mechanically verified. Live commissioning blocked before the first role invocation.**

## Run identity

| Field | Observation |
| --- | --- |
| Tested application commit | `ea8dcbe9d787fc228c04ade262739be3bd49d4d7` (v0.9.0) |
| Evidence window | 2026-11-29 23:53–23:59 UTC |
| Tool versions | Python 3.14.4, PI 1.7.0, Bubblewrap 0.11.1, Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0, Gitleaks 8.24.3 |
| Stage reached | Stage B, exact offline PI adapter invocation. Stage C mechanical baseline checks were also completed. |
| CLI exit and status | Exit 2. The Shared Bridge confirmation gate rejected the preflight runtime before a live output directory was created. |
| Original target revision | `d5b6c501ff2968ac44c5ac6672ec630266524f7e` |

## Gates

| Gate | Result | Sanitized evidence |
| --- | --- | --- |
| Release architecture audit | Pass | `check_architecture.py` exited 0. |
| Release quality suite | Pass | `check_quality.py` exited 0. Ruff and strict mypy passed, 236 tests passed with 94.60% branch-inclusive coverage, and Gitleaks reported no leaks. |
| PI CLI flags | Pass | PI help listed every adapter flag. The exact argv reached provider selection on the second offline probe. |
| PI provider registration | Fail | The adapter disables extension discovery and passes no explicit extension. PI returned `Unknown provider "rackai"`. |
| Dedicated configuration and isolation | Partial | The verifier ran as namespace UID 65534 with zero effective capabilities, a writable disposable view, and no network access. Probes confirmed that the controller, original checkout, host credentials and Docker socket were inaccessible. PI preflight used a read-only project view, disposable agent state and no network. Shared Bridge–only PI egress is pending. |
| Actual Shared Bridge / Maxi-Brain routing | Not run | Intended provider/model is `rackai/maxi-brain`. No inference request was sent and no RackAI invocation evidence exists for this run. |
| Smoke baseline | Pass | Whole-repository architecture audit, Ruff, strict mypy, two tests with 100% branch-inclusive coverage, Gitleaks and the requester baseline command all passed. This is mechanical evidence. |
| Independent intake and design | Not run | Workflow did not start. |
| Tester red failure and reviewer preflight | Not run | Workflow did not start. |
| Implementation and final gates | Not run | No candidate was created. |
| Independent tester and reviewer acceptance | Not run | No candidate was created. |
| Original checkout unchanged | Pass | Both checkouts were clean after testing. The original target Git tree matched the supplied fixture tree, `21cba4162cd1965292957b37213f288307daf9d4`. |
| Accepted manifest | Not produced | Final acceptance is blocked before assignment start. |

## Performance and recovery

The two offline PI process probes took 0.37 s and 0.42 s. These times cover CLI startup only. There were zero engineering role invocations, inference requests, developer attempts, consultations and workflow recovery rounds. Role timings, token usage and throughput are unavailable. The verifier ran the smoke baseline's mandatory commands in 0.04 s (Ruff), 0.81 s (mypy), 0.40 s (pytest coverage) and 0.48 s (Gitleaks).

## Blocker 1 — PI agent directory needs writable scratch space (resolved on host)

- **Stage and classification.** Stage B, host isolation preflight, at the tested application commit above.
- **Observed.** The first exact argv probe exited 1 during PI startup. The error was `EROFS` creating `trust.json.lock` in the dedicated agent directory.
- **Host correction.** The wrapper now supplies a fresh temporary filesystem for PI agent state on each invocation and mounts the operator's settings file read-only. The project view stayed read-only and egress stayed denied. The second probe reached provider selection.
- **Evidence.** `pi-compatibility-attempt-1.log` and `pi-compatibility-attempt-2.log`, retained on Sidecar.

## Blocker 2 — the approved adapter does not register the RackAI provider (open)

- **Stage and classification.** Stage B, PI adapter compatibility, at the tested application commit above.
- **Observed.** PI's existing Sidecar RackAI extension registers the `rackai` provider, acquires a Shared Bridge reservation, and sends inference to the scoped RackAI endpoint. An offline model listing using the existing PI setup showed `rackai/maxi-brain`. With the adapter flags and dedicated configuration, PI exited 1 with `Unknown provider "rackai"`.
- **Cause.** `PiAgent._execute` supplies `--no-extensions` without an explicit `--extension`. PI's help states that `--no-extensions` disables discovery and permits explicitly supplied extensions.
- **Offline reproduction.** Run this with a dedicated config inside the network-denied PI wrapper, passing a test line on stdin.

  ```sh
  printf '%s\n' 'Offline compatibility check only.' |
    pi --print --mode text --no-session --no-extensions --no-mcp \
      --no-skills --no-prompt-templates --no-context-files \
      --agent-dir "$DEDICATED_AGENT_DIR" --provider rackai --model maxi-brain \
      --system-prompt "Offline CLI compatibility check." --tools read,grep,find,ls \
      "Follow the engineering assignment supplied through stdin."
  ```

- **Fail-closed state.** `confirmed_shared_bridge` remained false. The Hephaestus CLI exited 2 with `Operator must confirm PI provider is routed via Shared Bridge`. There was no inference or live output directory.
- **Evidence.** `pi-compatibility-attempt-2.log`, `cli-preflight.log`, and `final-verification.log`, retained on Sidecar.
- **Proposed application change for review.** Support one operator-allowlisted RackAI provider extension as an explicit `--extension` argument. Retain `--no-extensions`, the MCP, skill, context and template restrictions, and the read-only tool allowlist. Add regression coverage for the resulting argv and rejection of unapproved extensions. Then qualify Shared Bridge–only egress, correlate a PI probe with RackAI's Maxi-Brain invocation evidence, and run the smoke assignment in a fresh output directory.

The initial test changed only the dedicated deployment and preflight infrastructure. The application and existing services were left untouched. HappieChappie work has not started. Raw artifacts remain on Sidecar.
