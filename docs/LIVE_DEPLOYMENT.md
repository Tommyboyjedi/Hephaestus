# Initial Sidecar deployment and live validation

Status: Stage A and B passed; live intake approved at 186b7f6. Architect exhausted its first invocation and returned invalid multi-object stdout on retry (PR #5 comment 7271395425). After CI passes, qualify the unified indexed context retrieval/no-tools invocation against the existing sandbox/provider and rerun the same smoke revision. No size-based mode or raw tool fallback; validate context requests and actual role metrics. No prior infrastructure rebuild or scope/timeout expansion.

Approved starting application revision: ea8dcbe9d787fc228c04ade262739be3bd49d4d7 (v0.9).
Baseline CI: 236 tests, 94.60% branch-inclusive coverage; 22 engineering rules.
CI evidence: https://github.com/Tommyboyjedi/Hephaestus/actions/runs/46324878565

## Responsibility and token budget

- Codex is the host operator: inspect Sidecar, install, configure, execute and collect evidence.
- ChatGPT is the engineering reviewer: diagnose reported application defects, propose regression
  tests and commit reviewed fixes to this branch.
- PI and Maxi-Brain perform the actual live engineering assignment. All model calls use the
  existing RackAI Shared Bridge; no hosted inference or direct GPU service access.
- Keep existing services and production repositories untouched. No scheduling service, UI,
  automatic promotion or project-manager replacement is commissioned.
- Report application defects on this PR and stop the failing stage. Do not spend Codex tokens
  repeatedly attempting application fixes. Small site-specific infrastructure corrections are
  permitted after diagnosis, with changes recorded. Do not modify Hephaestus source or weaken
  its governance to obtain a pass.
- After an application fix lands, fetch the branch, verify the exact revision and rerun the
  affected stage plus any invalidated checks. Use a fresh run directory. Preserve earlier evidence.
- Do not automatically merge the PR. Only the user authorizes promotion.

Read AGENTS.md, docs/DEPLOYMENT.md, docs/ENGINEERING_STANDARDS.md and examples/smoke/README.md.
The requirements below supplement, not replace, those documents.

## Stage A — installation and static verification

- [ ] Record existing Sidecar Python 3.14 and PI versions, trusted executable locations and
  available isolation mechanism; inspect without modifying existing PI or other services.
- [ ] Clone this branch into a dedicated checkout and record the full commit SHA. Create its
  own Python 3.14 virtual environment. Install editable dev dependencies and trusted Gitleaks
  (CI uses v8.24.3).
- [ ] Run both shared self-check entry points. Record exit codes and test/coverage results.

Suggested commands from the dedicated checkout, with the venv active:

    git rev-parse HEAD
    python --version
    python -m pip install -e '.[dev]'
    gitleaks version
    python scripts/check_architecture.py
    python scripts/check_quality.py
    pi --help
    hephaestus run --help

Do not report a green CI result as on-host verification. Stop on any failed gate.

## Stage B — runtime and isolation

- [ ] Compare the actual PI CLI help and supported provider configuration with
  src/hephaestus/adapters/pi_agent.py. In particular verify --no-mcp, --no-extensions,
  stdin/print handling, explicit system prompts, agent directory, and read/grep/find/ls tools.
  If the bridge needs an extension, identify the exact requirement; report any adapter
  incompatibility for a reviewed fix rather than silently dropping safeguards.
- [ ] Configure a dedicated agent directory and operator-owned runtime.toml outside the checkout.
  Discover the real existing Shared Bridge provider/model identifiers locally; do not guess.
- [ ] Implement/validate trusted pi_prefix and verify_prefix wrappers against docs/DEPLOYMENT.md.
  Use an isolated identity, read-only role views, writable disposable verification views,
  trusted tools, no unrelated secrets or original/canonical workspaces, appropriate process
  limits and restricted egress. Verify the wrappers with positive and negative probes.
  Preserve stdin, stdout, stderr, working-directory semantics and exit status.
- [ ] Make a small real PI request using the chosen configuration and inspect RackAI evidence
  for the Maxi-Brain route. Set confirmed_shared_bridge=true only after that confirmation.
  Verify that the role process cannot reach unauthorized services and verification cannot use
  unapproved network access. No --allow-unsandboxed for this live commissioning exercise.
- [ ] Confirm no existing PI, Hermes, OpenCode, HappieChappie, ATHBA or RackAI configuration was
  changed without explicit approval.

If a host-specific prerequisite cannot be satisfied, stop and report it. No fake wrappers,
hosted fallback, fabricated route confirmation or blind retries.

## Stage C — first live five-role smoke assignment

- [ ] Create a fresh disposable committed project using scripts/create_demo.py.
- [ ] Run baseline tests and then the actual Hephaestus CLI with examples/smoke/task.md,
  examples/smoke/policy.toml and the validated runtime config. Do not give the agents the
  scripted test responses as a solution.
- [ ] Capture exit code, status.json, original revision, role sequence, real red failure,
  verification logs, test and reviewer assessments, and accepted-manifest if present.
- [ ] Independently verify that LowerFormatter substitutes through the existing Formatter
  Protocol, UpperFormatter still works, original tests are unchanged, the architecture registry
  is updated by the controller, all 22 requirements are assessed, and every mandatory gate passes.
- [ ] Verify original checkout contents and Git revision are unchanged. Compare accepted-manifest
  against candidate contents; never promote an unaccepted or incomplete candidate.

Example (choose fresh absolute paths; keep runtime outside the checkout):

    python scripts/create_demo.py "$SMOKE_REPO"
    (cd "$SMOKE_REPO" && python -m pytest -q)
    hephaestus run --repository "$SMOKE_REPO" --revision HEAD \
      --task examples/smoke/task.md --policy examples/smoke/policy.toml \
      --runtime "$RUNTIME" --output "$RUN_DIR"

Record nonzero exit codes without losing status/artifact evidence. Exit 3 is approval_required,
not a failure or authorization to normalize. The clean smoke baseline should not require
normalization; investigate any unexpected request.

## Stage D — acceptance and follow-up

- [ ] Publish a concise sanitized report using LIVE_TEST_REPORT.md on the PR.
- [ ] Review all blockers and regressions before proposing another assignment.
- [ ] Only after smoke acceptance, agree the next bounded live assignment (normalization approval,
  recovery/decomposition, then the HappieChappie benchmark). Do not start that larger work in this
  initial commissioning run.

This repository is public. Raw role prompts, runtime files, environment dumps, tokens, credentials,
internal addresses and raw operational logs must remain local with restricted access. Share only
sanitized excerpts and non-sensitive evidence references, not secret-bearing artifacts.

### Fault-tolerance commissioning

The e7a50eb smoke exposed a false structural rejection. The Architect challenge at fb19db1
is superseded. Do not deploy until the revised fault-tolerance changes pass CI and engineering
review. Rerun both host gates and the unchanged smoke. Capture role calls, diagnostics, recovery,
context requests, elapsed times and token counts. Do not preapprove normalization as a workaround.

After the unchanged smoke, run `python scripts/summarize_run.py "$RUN_DIR"` and compare
its per-role process counts with Shared Bridge evidence. Record actual served-model identity
and input/output tokens from RackAI telemetry, not byte estimates or configured alias.
A CI scripted-control result is not live model calibration. Report the first failing
role and preserve all attempts; do not approve normalization merely to move forward.

### Five-role commissioning

The first feature-specific role is now Specificator, following intake and any explicitly
authorized normalization. Capture the typed behaviour specification and each role's trace,
including resolved exact request spans, full span accounting, unresolved ambiguity, same-role corrections, and all
previous on-host and Shared Bridge evidence. Confirm that the specification and original
request remain unchanged through the run. Do not hand-author a specification or supply
the scripted control answers to the live model. Review the completeness of the actual
specification and trace evidence independently; IDs are not proof of semantic correctness.

On PR #6 also retain the request-index journal, both Specificator outputs if corrected, and
the mapping of constraint_refs and request_refs against the original task. Independently
check every clause, not just every line ID: existing-test protection, verification settings,
no separate abstraction, typed test methods and other explicit constraints must survive.
The pinned smoke task and fixture remain unchanged.

### PR #6 red-test and addressed-evidence rerun

Retain `*-red-assessment.json`, `*-red-xml.json`, all original/corrected test proposals,
checkpoint manifests, Reviewer evidence-address records and delivered context pages.
The direct pytest red command now has controller-added reporting flags in its disposable
verification view; verify that the existing isolation wrapper allows that report.
Confirm that an invalid provisional test set is removed before recommissioning Tester;
no preflight or Developer is permitted after exhausted invalid-red correction. Independently
check Unicode expectations against Python str.lower semantics, existing-only tests and
the typed method/registry constraints. Do not treat a clean assertion-only red run as
proof that every expected result is correct. Keep task, original fixture, runtime and
mandatory engineering gates unchanged.

The next qualification must retain the preflight red_gate assignment field and both phase-specific
prompts. Verify that expected assertion failures and pending implementation are not treated as
final verification failures. Capture any red_exit_code, red_report_defects or red_gate_integrity
claim and the controller's actual disposition; semantic vetoes remain authoritative. If the run
reaches implementation, retain current green verification and final acceptance separately from
historical red evidence. Never bypass a veto or alter the smoke task to make it pass.

For the next run retain the indexed coverage_required values. The first-line document title
may be unreferenced, but all body spans must be accounted for and the complete original
title and request remain available to every feature role. Check semantic fidelity to both.

In the next live qualification retain prior rejected reports, missing_trace_ids, any
trace_additions output and trace-assembled journal records. Confirm existing entries and
artifacts are unchanged during a trace-only correction and full validation follows.
Verify that technical constraints and controller-owned registry actions remain accounted
for, and independently check the Architect's and Tester's Unicode examples against
Python str.lower rather than trusting their trace IDs. The fixture and task are unchanged.

### Behaviour-first default workflow (PR #6)

After green CI and engineering review, retain the same pinned fixture/task/policy and validated
single-model runtime. Do not select the historical regression factory. Capture the initial frozen
hierarchy; per-behaviour start, rejection, subdivision, rollback and completion journals; exact
checkpoint manifests; method selectors and XML/exit evidence; child closure and final parent
and integrated assessments. Confirm every local commission traces its selected behaviour and
preserves the full request and constraints. For an eligible commission, verify that two rejected
submissions trigger direct Specificator subdivision without Architect complexity diagnosis,
and that a successful informed correction does not split. No intentionally induced live fault
is required if none occurs naturally; scripted CI exercises those paths separately.
Confirm appended methods preserve prior accepted test bytes, every original test is unchanged,
previously accepted behaviours still pass, and already-satisfied leaves do not invoke Developer.
Only the final integrated acceptance may create accepted-manifest. Preserve actual route,
token and process telemetry for each role; report failures without weakening gates or altering
the task.

Retain `*-green-selectors.json`, `*-green-assessment.json` and `*-green-xml.json` at each
local, parent and integrated acceptance. Check that the selected identities accumulate and
every previously commissioned method actually executed. For focused invalid wire output,
retain both raw submissions and their controller role-failure diagnostics. The PI adapter
does not silently spend a second report correction budget; a successful transport response
with invalid report content counts as one rejected submission. Do not treat process/bridge
failures or exhausted retrieval limits as behavioural complexity.

For the next unchanged live run, confirm the provisional Tester lint command precedes red
and preflight, and test_lint_evidence is available to Reviewer. A rejected lint proposal
must return to Tester, never Developer; no frozen-test edit is authorized. Confirm any
subdivision prompt contains only the active parent and parent_request_spans, inherited
constraints, policy and failure/correction evidence (the full original input is retained
in the controller journal). If a split is attempted, inspect its actual child scenarios
as well as its reference IDs. The empty-input behaviour must not expand into unrelated
ASCII/Unicode siblings. Preserve all earlier evidence; no task or runtime changes.

For the next unchanged live run, inspect Architect contract identity normalization before the
Tester starts. A bare symbol or exact qualified identity must resolve to the same registered
binding. A genuinely incorrect qualifier or missing binding must return to the Architect, not
Developer. Confirm the full actual implementation contract and consumer checks still run.
