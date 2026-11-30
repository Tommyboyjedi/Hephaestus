# Hephaestus

Five independent AI roles, one local inference model, controlled engineering delivery.

Hephaestus is an independent product, not a replacement for HappieChappie, Hermes/n8n,
PI, RackAI or ATHBA. HappieChappie commissions work; Hermes or n8n manages projects;
Hephaestus owns the engineering assignment; PI runs isolated role contexts; RackAI Shared
Bridge routes inference to Maxi-Brain.

## Workflow

1. Snapshot an explicit Git commit without touching the original checkout; verify baseline.
   Audit the entire repository and obtain independent intake approval. If any noncompliance exists,
   require one requesting-agent approval before running behavior-preserving normalization.
   Pass `--approve-normalization` with the initial request to preapprove; otherwise stop with
   `approval_required` and an approval-required.json report before any refactoring.
   Establish a separate, verified normalized baseline; failure blocks feature work.
2. Specificator translates the original requester task into a frozen, grounded Given/When/Then
   behavioural specification. Escalate material ambiguity to the requester.
3. Architect designs the solution and contracts against every behavioural identifier.
4. Tester independently challenges the specification and proposes new tests; controller validates
   scope and validates them provisionally.
5. Require an expected red exit code before implementation. Direct pytest commands additionally
   require assertion-only red evidence in new test files and no execution errors; an invalid
   provisional proposal is restored and may be corrected by Tester before tests are frozen.
6. Reviewer preflight checks design, actual red evidence and test adequacy before development.
7. Developer reads candidate and proposes complete file replacements; controller applies only
   authorized source changes. Developer cannot modify accepted tests, dependency manifests,
   verification configuration or operator-protected paths.
8. Controller checks new Python behavioural classes against Protocol contracts, verifies hashes,
   and runs trusted verification commands on disposable copies.
9. Tester independently assesses the delivered behaviours, then Reviewer independently evaluates the actual baseline-to-candidate diff, SOLID, polymorphism,
   scope, test adequacy and correctness.
10. Failed gates return evidence to a fresh developer context, up to the configured attempt budget.
11. Only all green verification commands, complete behavioural traces, Tester pass and strict Reviewer approval produce accepted status.
   Otherwise the assignment is blocked. No auto-push, merge or deployment.

Roles may request bounded, read-only consultations through the controller. Material changes
require operator approval and a new assignment. A blocked run produces escalation.json with
an actionable reason for Hermes/n8n; review criteria require supporting evidence.

All role sessions are separate and use explicit role-specific prompts with one configured
Shared Bridge provider/model route. Agents receive indexed repository evidence and may request
bounded controller-mediated retrieval; PI tools are disabled. They return typed JSON. A
controller-mediated file replacement is the only supported write path. Roles run sequentially.

## Sidecar quick start

    git clone https://github.com/Tommyboyjedi/Hephaestus.git
    cd Hephaestus
    python3.14 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e '.[dev]'
    python -m pytest -q
    ruff check .

Copy examples/runtime.toml and examples/policy.toml outside the target repository; edit them
with actual approved PI configuration and narrow project-specific path globs and commands.
Use a dedicated PI agent directory and confirm the provider is connected to RackAI Shared Bridge.
Read docs/DEPLOYMENT.md before running any agent. For the first real five-role assignment,
follow examples/smoke/README.md; it exercises substitution through an existing Protocol. The existing PI installation is not modified.

    hephaestus run --repository /path/to/disposable/project \
      --revision HEAD --task /path/to/task.md \
      --policy /path/to/policy.toml --runtime /path/to/runtime.toml \
      --output /path/to/new/run-directory

Output: status.json, original baseline, normalized-baseline (if required), candidate, sequence-numbered JSON evidence,
raw role outputs, verification logs and an accepted-manifest if successful. Exit 0 accepted,
1 blocked, 2 configuration/start failure, 3 normalization approval required. Exit 3 is an
intentional handover to the requesting agent, not a failure. The requesting agent can resubmit
the same task and exact revision from approval-required.json, with a new output directory and
`--approve-normalization`. Any other exit or missing status is a failure. Never treat a candidate directory alone as an accepted result.

## Design decisions

- Python 3.14, no runtime third-party Python dependencies.
- Composition, typed Protocol interfaces and SOLID checks, not a new inference client.
- Fresh sessions rather than shared conversation histories; structured handovers.
- Tests are authored before implementation, immutable for that assignment.
- Verification commands and allowed paths are controlled by an operator outside agent context.
- Operator-selected authority documents are supplied from the pinned baseline to every role and protected.
- No service/UI/database for this first CLI slice. Run evidence is immutable-by-convention local
  artifacts, not an operational task database. Hermes/n8n owns scheduling and persistence.
- PI extensions and MCP are disabled initially to avoid context injection and extra tools. Integrations
  must be reintroduced deliberately after the basic five-role benchmark succeeds.

## Limits (v0.3)

This is the initial implementation, not a production security boundary or a live verified
Sidecar deployment. See docs/DEPLOYMENT.md. PI flags and Shared Bridge configuration need
on-host validation. Read-only PI tool lists are not OS sandboxing. Verification executes candidate
code, so isolation is required for untrusted jobs. The wrapper contract is provided; site-specific
sandbox wrappers and egress enforcement are not shipped. The operator must explicitly acknowledge
unsandboxed mode for trusted disposable development only. No secrets in task/evidence files.
Static Protocol checks are structural and incomplete; they cannot prove SOLID or Liskov semantics.
Existing Protocol definitions are frozen; new classes need contracts or explicit policy exemptions.
All application class methods must be typed, with at most two substantive parameters. The target
project still needs its own trusted typing, coverage, lint and semantic verification suite.
A red exit code alone is not proof of a meaningful test failure; independent review remains required.
Full-file proposals support additions and replacement, not deletion or renaming.
No cross-job memory, distributed swarm, automatic restart or remote API in this initial version.

## Self-compliance (v0.2)

Run `python scripts/check_architecture.py`, `mypy --strict src/hephaestus scripts/check_architecture.py`,
`ruff check .` and `python -m pytest --cov=hephaestus --cov-branch --cov-fail-under=90`.
The architecture registry and CI enforce the same standards on Hephaestus itself. See architecture docs.

## v0.4 acceptance boundary

Architect approves exact source paths inside the operator's policy. Developer proposals cannot
expand that scope. After implementation, the Tester independently assesses actual verification
and candidate evidence before Reviewer final acceptance. Either role can veto a green suite.

## v0.6 object-only contracts

The operator requires class-only implementation, frozen configuration defaults and typed
records rather than dictionary-based service interfaces. JSON remains the PI wire and run
artifact format; the application exchanges typed role messages and manifests.

## v0.7 classified packages

Source modules are organised by architectural responsibility with one class per file. See
[ENG-017–021](docs/ENGINEERING_STANDARDS.md) for the enforced package/dependency rules.

## v0.8 shared acceptance

The same repository-wide architecture.json audit and mandatory quality command plan are used for
Hephaestus CI, incoming projects, normalized baselines and final candidates. A requester cannot
replace lint, strict typing, 90% branch coverage or secret scanning with a weaker verify command.

## v0.9 bounded recovery

Persistent implementation failure triggers independent diagnosis and one bounded recovery round.
Architects may specify ordered behavioural steps in initial or recovery plans; the controller
commissions each separately and accepts only the full, independently verified candidate.

ENG-022 requires repository-wide duplication review and a shared mechanical Python clone gate.

## Behavioural specification

Every feature role receives the original requester task and the immutable specification with stable
BH identifiers. Trace completeness is a mandatory deterministic check, not proof of semantic
correctness. The Specificator is a separate AI role, not a second model or a technical architect.
See docs/ARCHITECTURE.md and docs/FAULT_TOLERANCE_PLAN.md.

The controller assigns stable REQ IDs to original request lines and retains their verbatim text.
The Specificator cites these IDs instead of reproducing quotations; all mandatory request
spans must be accounted for. A leading top-level Markdown title separated from a nonblank
body remains indexed and binding in meaning but does not require a redundant reference. Independent semantic review is still mandatory.
