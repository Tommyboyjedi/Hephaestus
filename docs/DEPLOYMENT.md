# Deployment and acceptance

## 1. Local verification

Install with Python 3.14 in a new venv; run the full self-compliance checks documented in README.md. Test the actual PI CLI flags with
pi --help. This version uses print mode, text output, explicit provider/model, a dedicated
agent directory, explicit role-specific system prompts, no extensions/MCP/skills/context
files/templates and read,grep,find,ls only.
If the installed PI version lacks these options or Shared Bridge requires a provider extension,
stop and adapt the adapter with a tested, narrowly allowlisted provider extension. Do not switch
to a hosted model. Do not silently drop a security-related option.

## 2. Runtime

The operator must configure the exact existing Shared Bridge provider and Maxi-Brain identifier;
verify a small request in RackAI logs before setting confirmed_shared_bridge=true. That field
records an operator assertion, not a network attestation. Keep auth outside the repository and
out of captured role evidence. Restrict run artifact access and redact before sharing.

pi_prefix and verify_prefix are argv prefixes for trusted site-specific isolation wrappers.
The wrapper receives the actual executable and arguments, inherits the disposable workspace
as working directory, and preserves stdin, stdout, stderr and exit status. Wrappers must
provide filesystem isolation (read-only agent view, no access to canonical candidate,
controller, original repository, other jobs or secrets; only required provider config),
process limits/cleanup, and network isolation (PI can reach Shared Bridge only; verifier
network disabled except explicitly approved disposable services). The verifier requires write
access to its own disposable view and dedicated test services. Use dedicated service identity;
do not expose production DB, Git credentials or Docker socket. Prefix presence is not proof
of isolation. Audit wrappers before using live mode. Unsandboxed mode is explicit development
opt-in, never use it against production or unknown candidate code.

The project-specific trusted verification suite should include full regression, coverage,
lint, typing, compliance, secret scanning and any applicable frontend checks, using absolute
trusted executables when needed. Use a disposable DB, not production credentials.
Keep operator policy and commands outside target repo. Set authority in policy.toml to the exact
tracked project standards and approved architecture files; their pinned contents enter every role
context and cannot be changed by an agent. Missing or oversized documents block the run.
Guard test runner configuration,
fixtures, dependencies, workflow files and architecture contracts via immutable patterns.
For adversarial security, mount independent tests and runner outside candidate control;
v0.1 freezes content but does not defend against malicious Python import/test-runner manipulation.

## 3. First live benchmark

Use a tiny disposable Python project before HappieChappie. Confirm each role gets an independent
context, the approved model handles JSON, logs correlate with Shared Bridge, the original
checkout remains unchanged, and the tester's new tests fail on baseline then pass after changes.
Exercise rejected edits to old tests, dependency changes, reviewer rejection and retry exhaustion.
The reviewer preflight inspects the actual red failure output before any development. A red
exit code is still not mechanical proof of a meaningful assertion; independently inspect the evidence.
Commands must not modify tracked source or tests even inside their disposable execution view.

Then benchmark HappieChappie from 946b07893e02a9588eaa32edba812fc800014680 in an isolated
environment. Protect existing rollback, memory isolation and recovery tests. Configure approved
source/test paths and the full project pipeline. Compare attempts, regressions, test integrity,
token use and accepted outcomes against single-agent PI. The source baseline may need its
existing Python/DB setup; do not modify it to make the benchmark pass.

## 4. Integration contract

Hermes/n8n invokes the CLI with operator-created task/policy/runtime inputs, a pinned revision
and a unique output directory. It captures exit status, status.json and escalation.json when blocked and stores the job
reference. An accepted candidate requires operator or separate trusted promotion; compare
accepted-manifest to candidate before importing changes. An interrupted or blocked run
must not be promoted. Retry with a new run directory. No long-running API or scheduler
is included; external project management retains responsibility for job lifecycle.

Mandatory normalization can relocate files outside the ordinary feature scope, but not protected
or explicitly immutable paths. If feature scope refers to obsolete paths after normalization,
resolve that operator authority before continuing; never silently expand feature scope. Inspect
normalized-manifest and normalized-baseline separately from the final accepted-manifest.

The requesting agent can supply --approve-normalization on the initial request. Otherwise exit 3
and status.json status approval_required hand the decision back, with approval-required.json
containing the exact snapshot revision and evidence filenames. To approve, submit the same job
at that pinned revision with a new output directory and --approve-normalization. No separate
approval database, waiting process or project-manager role exists inside Hephaestus.

Verification environments must provide Python 3.14, Ruff, mypy, pytest, pytest-cov and Gitleaks
(v8.24.3 used by CI). The approved isolation wrapper must expose these trusted executables and
project dependencies without allowing candidate code to replace them. The requester-owned verify
commands are additional. Missing tools or inadequate baseline quality block acceptance.

### Explicit RackAI provider extension

For `provider = "rackai"`, supply `provider_extension` as the canonical absolute path to the single
reviewed local RackAI extension entrypoint, and `provider_extension_sha256` as its SHA256 digest
(`sha256sum` on the approved file). Keep both outside target/output directories and runtime config
operator-owned. The controller validates the file before composing the workflow and before each
PI invocation. It supplies exactly one explicit `--extension` while retaining `--no-extensions`
and all other restrictions. No extension discovery or additional extension list is enabled.
Other providers cannot use this option. Missing, invalid or changed approval fails closed.
The host must mount the entrypoint and its audited dependencies read-only at the same paths in
the role sandbox. The digest pins the entrypoint only; dependency integrity and restricted egress
remain host responsibilities. Audit extension behavior (including any registered tools/hooks).
Do not set the Shared Bridge confirmation flag until a real sandboxed probe is correlated with RackAI.

### Bounded complete-repository context

The PI adapter collects the complete disposable file view when all files are UTF-8 text, there are
at most 100 files and the serialized snapshot is at most 64,000 bytes. It supplies this evidence
in stdin and uses `--no-tools` (documented PI CLI option; verify installed support and provider
registration on Sidecar). Larger/binary repositories retain the existing read-only tool allowlist
and explicit exploration guidance, not a hard tool-call cap. Never mark a partial snapshot complete.
The same strict one-object wire decoder, role scope checks, approved provider and sandbox apply.
Each retry retains its actual prompt/system/raw output artifacts when available. No timeout increase.
