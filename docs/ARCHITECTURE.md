# Architecture and authority

| Role | Authority | Success |
| --- | --- | --- |
| Specificator | Specifies observable requester behaviours; no writes or technical decisions | Faithful, testable specification |
| Architect | Proposes design, contracts and invariants; no writes | Smallest correct maintainable design |
| Tester | Proposes new tests only | Exposes defects and proves requirements |
| Developer | Proposes scoped source changes | Implements approved design without regressions |
| Reviewer | Independent quality decision, no writes | Rejects unsupported claims, coupling and defects |
| External project manager | Assigns task, manages schedule and escalation | Delivery |
| Controller | Enforces deterministic gates | Never accepts a failed gate |

Architect design is not authority to change operator-approved requirements. Reviewer receives the complete baseline-to-candidate unified diff, independent verification logs,
and the approved requirements, rather than relying on the developer's account. Reviewer can reject,
but cannot modify tests, requirements or code. Developer receives feedback and must revise within
the attempt budget. A changed requirement or defective frozen test requires an operator decision
and a new run; no role can quietly redefine it.

Core ports: Agent and Verifier in domain.py. PiAgent and LocalVerifier implement them structurally.
Workflow composes EngineeringTeam, Workspace and Standards. Policy is operator-owned. The
agent adapter is replaceable without changing workflow semantics. The project is intentionally
not a second task system, editor, inference engine or memory server.

SOLID enforcement combines AST checks for new public behavioural classes and Protocol injection,
trusted project typing/compliance and independent reviewer checks for all five principles.
New behavioural components should be discoverable and substitutable even when only one concrete
implementation currently exists. Explicit exceptions are operator policy, never agent-created.

Security model: candidate and baseline are disposable Git snapshots; no Git metadata or
uncommitted source is included. Role views and verification views are copies. All roles receive
controller-supplied evidence and bounded retrieval; PI tools are disabled. External OS isolation is still required. Test files and configuration are
protected with path authorization and hashes. The controller does not claim semantic proof
of every invariant. The independent verification suite and operator remain ultimate authority.

## Self-compliance

Hephaestus uses its own explicit ports: Agent, Verifier, ProcessRunner, TeamPort, WorkspacePort,
JournalPort, StandardsPort, RepositoryPort and WorkflowPort. Concrete construction is centralized in
composition.py; Workflow receives a TeamPort and a value object containing abstract factories
a StandardsPort and a RepositoryPort. PI and verification share an injected ProcessRunner, not duplicate process
management. The CLI invokes WorkflowPort and knows only the composition entry point.
The self-compliance audit covers every production class, structural contract methods, injection,
class size and method arity; strict mypy checks structural signatures. Semantic SOLID and Liskov
properties require review and behavioural tests, not merely an AST check. The CI gate must pass
before release; a configured gate is not proof of a passing run.

## Role collaboration and escalation

The specificator owns behavioural specification, architect owns design, tester owns test proposals,
developer owns source proposals, reviewer
owns independent preflight and final quality decisions. Only the controller routes work.
Specificator and Architect can escalate to operator; tester to architect/operator; developer to architect,
tester, reviewer/operator; reviewer to architect/tester/operator or reject implementation
back to developer. Each role invocation permits at most two successful consultations before a
third request exhausts its budget. The consulted agent receives a fresh read-only context and
returns advisory clarification only. An advice requiring changes to scope, approved design,
frozen tests or dependencies stops the assignment. No role can rewrite its own acceptance policy.
Every started blocked run emits escalation.json and status.json for external project management.

JournalPort owns the evidence and escalation persistence contract; consumers do not rely on the
journal's filename convention. Verification output is complete within a 400,000-character
review budget, otherwise the assignment is blocked. Verification commands may create scratch
files, but changing tracked inputs in their disposable execution view is a blocking failure.

## Final acceptance and scope

DeliveryPort separates implementation correction from workflow preparation. Architect source_paths
are exact, operator-authorized files, immutable within the run. The tester has a separate
post-implementation test_review phase with an evidence-backed pass/fail report. Acceptance needs
all deterministic gates, tester pass and independent reviewer approval. Both vetoes are binding.

The production package is classified into interfaces, data_classes, configuration, controllers,
services, repositories, adapters, validators, factories, enums, exceptions and entrypoints.
The architecture registry references fully qualified module/class paths. The package gate is shared
by the self-audit and candidate validation; tests mirror the classification structure.

## Intake governance — one standard

Use of Hephaestus makes normalization mandatory if needed. The requesting agent must approve
it once per job, either upfront or after receiving approval_required. No approval means no
refactoring or feature work; no legacy-standard bypass. Hephaestus does not manage approval
queues or project scheduling.
The original revision is retained. The intake review and whole-repository structural scan precede
feature design. An architect scopes behavior-preserving migration, the tester owns test relocation
and preservation, the developer owns source migration, and the reviewer independently approves
only after the whole repository and trusted verification pass. Feature work starts against the
normalized baseline; the final full-repository scan cannot be bypassed by narrow feature scope.
Protected files remain protected; a conflict escalates and blocks, never permits legacy rules.

## Reviewer-led recovery

Delivery records correction evidence and invokes Recovery after exhaustion or a rejected preflight.
Recovery requests an independent diagnosis, restores a clean checkpoint, routes to the responsible
role, then obtains new red evidence and reviewer approval. StepDelivery separately commissions each
architect-defined BehaviourStep, restricts writes to that step, and records completion; only the
combined candidate can be accepted by Delivery. The default is one additional recovery round,
with at most six steps and a bounded PI invocation retry. Invalid or unauthorized recovery blocks.

The shared ArchitectureAudit invokes DuplicationInspector through DuplicationPort for production
Python clone detection. Reviewer ENG-022 covers semantic duplication beyond the mechanical gate.

## Unified repository context

RepositoryIndex and RepositoryContextBuilder own evidence discovery, ranking, paging and retrieval
state for every role. PI receives the same typed context protocol regardless of repository size;
requests cannot escape the pinned view, repeat a delivered page or reset the budget on retry.

Page-level lexical search automatically retrieves up to three new matching pages per request, including later sections of files already listed. Previously supplied pages are excluded from search prefetch.

Independent intake is solely the Reviewer's responsibility. Mechanical facts and report validation
are controller-owned; no Architect adjudication or voting. See FAULT_TOLERANCE_PLAN.md.

## Behavioural specification and traceability

The feature pipeline is intake/authorized normalization, Specificator, Architect, Tester,
Reviewer preflight, Developer, Tester assessment, Reviewer final acceptance. The Specificator
is a fifth independent role, using the existing agent/Shared Bridge route. It receives a
behaviour-focused prompt without the engineering rulebook. It cannot change code, tests,
architecture, technical constraints or requester authority. Material ambiguity is escalated.

The controller validates a typed specification of sequential BH identifiers, Given/When/Then
scenarios, controller-owned exact request-span references and preserved explicit constraints. The specification
is journaled and retained unchanged throughout delivery and recovery. The original task and
operator policy remain authoritative. Feature design, test proposals, implementation and
positive assessments require trace entries for every behaviour. Individual implementation steps
may cover subsets, but their union must cover the whole specification. Actual test/implementation
traces are passed forward with the frozen specification and design. Negative assessments remain
binding without pretending all behaviour has been established. Trace identity and completeness
are mechanical checks; the truth and adequacy of the evidence require independent judgement.

### Request provenance index

Before feature specification, the controller indexes each nonblank physical request line under
its stable REQ identifier (original line number), retaining verbatim text and line endings.
The original task and index are both journaled. Specificator supplies request_refs for each
behaviour and constraint_refs for explicit requester constraints; it never retypes quotations.
All spans marked coverage_required must be accounted for and all references must exist.
Only a first-line top-level Markdown title followed by a blank separator and nonblank body
has optional reference coverage. It remains verbatim in the index, with its original ID, and
its meaning must be respected by every role. Standalone headings, embedded headings, code-like
lines and all body spans remain mandatory. This is a conservative formatting convention, not
semantic proof that the title is redundant; independent semantic review still applies.
Duplicate references
within a record are invalid; a span may legitimately ground multiple behaviours and constraints.
All detected specification defects are reported together for the existing bounded correction.
The full index is preserved through feature development and recovery. This proves provenance
and line-level accounting, not that every clause was correctly understood. The Tester and
Reviewer independently assess completeness, including constraints within mixed-content lines.

## Provisional test validation and addressed review evidence

A direct pytest red command receives controller-owned JUnit XML reporting arguments
(`-o junit_family=xunit1 --junitxml=.hephaestus-red.xml`) inside its disposable verification view.
The original operator command is otherwise retained. A structured red assessment rejects
missing or malformed reports, mismatched counts, collection/setup/teardown errors,
non-assertion failures, skipped proposed tests and failures outside the proposed test paths.
It requires at least one new assertion failure and the configured expected exit code.
The XML failure message classifier conservatively recognizes pytest's ordinary assertion
messages, not arbitrary exceptions. The original XML and command result are journaled.
Non-pytest commands retain their existing exit-code and independent-review contract; no
framework-independent failure classifier is implied.

TestPreparation captures a manifest-pinned checkpoint after architecture and before new tests.
Invalid provisional proposals are discarded by restoring the verified checkpoint. The same
Tester gets the exact previous proposal, all red diagnostics and original requirements, with
one artifact-correction attempt by default, separate from malformed-report corrections.
Only an admissible red result proceeds to preflight with tests frozen. Recovery preflight
also enforces structured pytest red validity. Existing tests and frozen tests remain protected.
A valid Reviewer veto is never waived; a semantically wrong assertion that survives red
validation still requires independent preflight judgement and existing recovery/escalation.

Review findings cite a repository-relative page path and its existing controller offset,
or a top-level assignment field, or an indexed red/final verification record.
The PI adapter rejects source pages not delivered in that invocation; the controller
resolves the address against the pinned candidate or recorded assignment and journals its
content digest. No LLM-generated exact quotation is required. A reference proves provenance
rather than the truth or relevance of a claim. The absence of approved, not-yet-implemented
source is expected at preflight, not itself a defect.

### Lifecycle-specific review evidence

Feature and recovery preflight receive a controller-owned red_gate containing the observed
assessment, configured expected exit codes and acceptance. The preflight prompt evaluates
readiness to implement; the final prompt evaluates completed implementation and current green
verification. Historical red evidence is not final verification evidence. A preflight TDD
audit_discrepancy must identify a concrete mechanical assertion (red_exit_code,
red_report_defects) or specific contrary evidence about red_gate_integrity. An expected exit
code or empty recorded defect list contradicts a claim about that recorded field and requires
bounded report correction, not approval. An unresolved real audit integrity dispute still
blocks. Independent semantic rejections, including wrong test oracles, remain binding.

### Bounded trace-only correction

When an ordinary positive role report fails solely at the missing-trace check, the controller
retains the prior typed report and computes the exact missing BH IDs. The same role may return
a typed trace_additions report with exactly those IDs and nonempty role-authored evidence,
or replace the complete report if it discovers a substantive defect. A trace-only correction
cannot alter existing trace entries, files, design, verdict or other fields. Assembly is journaled
and the entire report passes the unchanged schema, trace, scope, authority and factual checks
before any application or acceptance. An unsolicited, incomplete, duplicate, foreign or empty
addition is invalid. The same report-correction and total invocation budgets apply.
Controller-owned technical obligations are normally explicit constraints, not product
behaviours; if a frozen behaviour concerns such an obligation, roles still account for it
using appropriate registry/design/verification evidence, not invented runtime tests.
