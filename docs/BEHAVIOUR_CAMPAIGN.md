# Behaviour-first delivery: architecture decision and migration

Status: behaviour-first lifecycle implemented as the default CLI path on PR #6; engineering
qualification and live model calibration remain separate gates. Do not promote incomplete or
unaccepted candidates.

## Invariants

- The Project Manager defines one immutable assignment. The Specificator owns the initial
  decomposition into the smallest independently meaningful observable behaviours. Only the
  Specificator may subdivide a behaviour.
- The Architect designs the technical solution to a commissioned behaviour, with full
  original requirements, constraints, repository context and accumulated contracts available.
  It does not routinely decompose functionality or decide whether complexity caused failure.
- The Controller schedules one meaningful behaviour at a time through the five existing
  role lifecycle. No model or role is added. Reuse shared interfaces and implementations.
- Two rejected submissions for an eligible commission trigger subdivision: the original
  submission and one informed correction containing the exact rejection diagnostic. A
  successful correction must not trigger subdivision. The Controller sends the failed
  leaf directly to the Specificator; no AI complexity diagnosis or Architect approval.
- The original parent is retained. Children inherit the original scope and constraints,
  are independently commissioned, and collectively must satisfy the parent. Completing
  children is not sufficient to accept the parent without integrated verification.
- Completed siblings remain protected. Roll back only provisional work from the failed
  behaviour to its verified checkpoint. No acceptance or deployment of partial work.
- Explicit requirement ambiguity, actual unauthorized writes, integrity failures, unresolved
  audit disputes and infrastructure failures are not solved by subdividing. A real semantic
  veto requires a changed artifact, never a repeated vote on an unchanged candidate.
- Bound subdivision depth, total nodes, children per split, role invocations and PI calls.
  Reject an unchanged or duplicate child, missing or foreign request references, and any
  attempt to expand authority. Mechanical checks do not prove semantic equivalence or
  genuinely smaller complexity; independent parent and final review remain essential.

## Migration sequence

1. **Hierarchy and typed routing (first increment).** Freeze root IDs and original request
   alongside a controller-owned immutable hierarchy. Focused commissions trace exactly one
   existing leaf. Retain the same-role correction mechanism. After two invalid report/fact
   submissions for a focused leaf, route straight to Specificator, validate the child proposal,
   assign stable hierarchical IDs, journal the result and return a typed subdivision outcome.
   The original assignment-wide workflow still executes in this increment; no claim that its
   live runs now use focused commissions or recursive delivery.
2. **Behaviour lifecycle and scheduling.** Replace the existing assignment-wide delivery
   loop with dependency-ordered leaf execution. Persist progress, immutable checkpoint
   identity, failure history, accepted design/test/implementation evidence, parent/child
   relationships and the typed outcome of every local commission. Consume subdivision
   outcomes, schedule children, re-enter normal lifecycle and retain completed siblings.
   Route exhausted test-artifact and implementation failures as well as invalid reports.
   Remove AI root-cause diagnosis from complexity recovery; keep genuine veto and operator
   escalation semantics. Do not run two alternative production workflows.
3. **Shared artifacts and lifecycle gates.** Retain one coherent cumulative architecture,
   validate registry and contract changes against prior accepted obligations, prevent
   duplicate implementations, and support independently designed tests in the same
   requester-authorized new test class/file without rewriting accepted tests. Protect
   original repository tests and verification configuration byte-for-byte; use explicitly
   validated controller-owned additions only. A behaviour already satisfied by an earlier
   increment or existing code needs real passing assertions and independent verification,
   not fabricated red failures or unnecessary source changes. New behaviour requiring code
   still needs valid red evidence before development. A local green result is not global
   acceptance. Preserve all mandatory quality gates and integrated regression checks.
4. **Parent closure and whole assignment acceptance.** Independently verify original parent
   scenarios against the combined children, then all original behaviours, constraints,
   complete candidate and whole-repository engineering standards. Only the final controller
   gate may emit the accepted manifest. Ensure vetoes are bound to behaviour and actual
   evidence; do not use split to evade a semantic rejection.
5. **Qualification.** Fault-inject every stage, including two rejections then direct split,
   successful retry without split, recursive subdivision, invalid/unsplittable children,
   bounds, rollback isolation, shared-file and already-satisfied behaviour cases, valid
   vetoes, integrated parent failures and false-positive negative controls. Run both gates,
   then the unchanged pinned Sidecar smoke through the same single Maxi-Brain model.
   Demonstrate repeatability before broader use.

## First increment decisions

Default maximum depth is three subdivisions below a root, six children per subdivision,
64 total nodes including roots; existing 128 role / 512 PI limits remain binding.
These are conservative initial operational limits, not estimates of model capability.
The existing report correction limit remains one (two submissions). A Specificator
subdivision report gets its own same-role correction; if invalid twice, it blocks rather
than recursively splitting an invalid definition. Local child proposals use sequential
BH-001 etc. IDs in the existing specification wire schema; the controller binds permanent
parent-derived identities. Children must collectively preserve exactly the parent's
request references and may not introduce new constraints. Textual distinctness and span
coverage are only mechanical checks, not proof of semantic equivalence.

The first increment creates the hierarchy in the actual workflow and implements/test-drives
focused report-level subdivision at the role boundary. It does not yet adapt the architecture,
test, developer and integrated review stages to individual behaviours. Do not pull for
live qualification until that migration is completed and gates pass.

## Current implementation and remaining boundaries

The default composition now runs BehaviourCampaign after intake, normalization if authorized,
and specification. Roots and children execute in their specified prerequisite order. The
controller captures per-behaviour baselines and consumes typed subdivision outcomes, retaining
completed siblings. FocusedPreparation and FocusedDelivery share rejection counts with
EngineeringTeam: a rejected report, invalid design/test artifact or failed implementation
consumes the same correction allowance for that commission. A prevented unauthorized file
proposal is eligible for subdivision; actual integrity failures are not.

FocusedTests permits only append-only new undecorated test methods in authorized campaign-created
Python test classes. Existing bytes and AST structure must survive. The verifier checks each
commissioned method against actual pytest JUnit results and exit status; missing, skipped,
unrelated or non-assertion failures do not establish valid red. Green before development
requires actual execution and independent acceptance, not manufactured failure. A successful
behaviour records completion evidence, not an accepted manifest. Every parent must pass
combined verification and independent assessments; all original roots must also pass integrated
acceptance, including the mandatory quality checks. The CLI does not use AI complexity diagnosis.

Current limits: focused test evidence requires structured pytest reporting; registry updates
must preserve existing bindings and exceptions (additive extension only); dependencies use the
Specificator's ordered sequence rather than a separate dependency graph. Parent closure uses
the combined executed tests and independent semantic assessments, not a mandatory new parent
test. A genuine preflight veto or independent rejection of an already-satisfied behaviour blocks
rather than voting again. Checkpoints support within-run rollback, not automatic crash/resume.
Historical assignment-wide code remains accessible only through the explicit regression factory
for the existing controls; migrate those tests and retire that harness before declaring the
legacy implementation removed. Existing controls do not establish qualification of the new path.

The unchanged smoke fixture is also exercised through the default factory with real pytest and
mandatory quality commands, scripted fault injections and independent parent/global vetoes.
Those checks establish controller mechanics only, not Maxi-Brain capability. Require green CI,
both on-host gates, and fresh live evidence before promotion.

### Acceptance evidence and controller-owned report correction

At every leaf, parent and integrated acceptance, the policy's existing pytest red command
is also executed with structured reporting as a cumulative green gate. The controller
requires exit zero, no structured defects, and actual execution of every test selector
commissioned by the active leaf and earlier accepted leaves. An omitted or skipped
commissioned test cannot be accepted simply because the process returned zero. The normal
verification and mandatory quality commands remain unchanged. Green selector sets,
assessments and XML are journaled separately from provisional red evidence.

For focused PI commissions, malformed JSON, invalid report wire schemas and citations
to undelivered pages now return a controller-owned typed rejection, rather than consuming
an independent adapter report retry budget. The controller issues one informed correction;
a second eligible rejection invokes the Specificator. Process failures, timeouts, context
retrieval limits and integrity errors retain their separate fail-closed handling. The
initial unfocused specification/intake retains the established invocation retry mechanism.

### First live behaviour-campaign qualification: preparation and split scope

The 12068b0 qualification demonstrated direct Specificator routing after two Developer
rejections, but mandatory Ruff discovered four defects in the frozen Tester artifact and
one in Developer source. The Developer could not legally fix the test defects. The focused
preparation controller now runs the same mandatory Ruff command against the provisional
candidate before red evidence and freezing, and retains the successful lint command record
in test_lint_evidence. A lint violation consumes the Tester's existing correction allowance;
the rejected test proposal is restored before correction, and two eligible rejections
route directly to Specificator. Ruff execution errors or verifier integrity failures remain
terminal rather than being classified as correctable lint defects. Full mandatory quality
checks still execute after implementation and during parent/global acceptance.

Both live subdivision reports attempted to introduce sibling scenarios and REQ-005 outside
the empty-input parent's REQ-003/REQ-004. The model's subdivision prompt now contains only
the failed parent, its exact request spans, inherited constraints and project policy, failure
and correction evidence. Full original task, tree and authority remain immutable in the
controller and are supplied to ordinary lifecycle commissions. Subdivision does not expose
the whole root specification as a fresh decomposition assignment. Child references still
require exact parent coverage, no foreign IDs, and nonempty unique references per child.
Diagnostics name allowed, foreign and missing IDs. No controller-authored child semantics,
automatic reference rewriting or extra retry is introduced. Even correct reference IDs
cannot prove that proposed children preserve the parent outcome; parent and integrated
independent assessments remain mandatory. A genuinely atomic parent may be unsplittable;
the Specificator must escalate rather than invent smaller requirements.

### Contract identity validation before commissioning tests

The b534da8 live run passed provisional Tester lint and red/preflight, but both Developer
attempts were rejected because an already-qualified Architect symbol was prefixed again by
the contract validator. The Controller now uses the same path-to-module naming algorithm
for existing and planned source files, accepts a bare class name or the exact module-qualified
class name, and canonicalizes the three symbol fields to bare names. It checks every planned
contract against the candidate registry and existing classes outside planned source scope before
test design. Wrong qualifiers, absent paths, missing bindings and duplicate canonical identities
are rejected as Architect-owned design artifacts, using the existing correction and rollback
mechanism. The raw Architect report is retained; subsequent commissions receive the validated
canonical plan. Pending classes in approved source scope still require actual structural,
consumer and whole-repository verification after implementation. No contract or gate is waived.

### Functionality-first staged compliance

The default focused campaign now separates provisional functional test design and independent
oracle assessment, minimal object-oriented functional implementation, and bounded same-role
refactoring against one compliance rule at a time. Full mandatory checks and requester
verification remain binding at acceptance. A test refactor must preserve test identities,
assertion expressions, previous accepted bytes and per-test baseline outcomes. Those mechanical
witnesses are not semantic equivalence: each otherwise admissible test refactor must receive
fresh independent oracle approval on its actual candidate before checkpoint promotion. A veto
restores the last verified checkpoint and blocks; no second vote on the unchanged candidate.
No extra role or unrestricted PI tools are introduced. Live qualification remains required.

The staged handover retains the original task, authority, architecture, selected behaviour,
specific diagnostic, actual test evidence and current artifact. It excludes unrelated campaign
history and duplicate role instructions. Full context remains journaled by the Controller.
Mechanical refactoring selects one detected rule group, reruns the checks, and requires that
group to disappear without introducing another failed group. The default budget is twelve
successful refactoring rounds per artifact, with the existing one informed correction per
round and the unchanged run-wide invocation limits.

A frozen current-leaf test may be disputed only after exhausted functional implementation
attempts produce real structured assertion failures limited to the current leaf. An independent
Reviewer must identify the failed selector and original requirement reference and explain the
incorrect oracle. A valid test stays frozen; an unsupported dispute blocks. A supported
dispute permits one Tester re-preparation from the pretest checkpoint, preserving the earlier
accepted tests and the AST of uncontested methods. The affected leaf must repeat red verification,
oracle review, test compliance and preflight; the Developer never edits tests. This is not
deterministic proof of the oracle's correctness: independent semantic judgement remains required.

The earlier sections describe the historical progression; staged compliance supersedes the
old rule that a lint rejection consumes the functional submission budget and causes subdivision.
Final semantic vetoes remain binding. The staged loop addresses detected mechanical rule groups;
it does not automatically rewrite architecture or resolve every qualitative SOLID judgement.

### Controller-owned functional test structure

Ordinary functional Tester reports now contain typed test descriptions and Python statement
bodies, not complete files or self-reported trace metadata. The controller resolves one
authorized test target (an explicit unique path or unique source-mirrored path), generates
class and method names, preserves existing test bytes, adds guards for direct imports of
missing approved implementation modules, and records the actual commissioned selectors.
Association is not proof of semantic coverage: existing structured red, independent oracle,
refactoring and full acceptance controls are unchanged. Test disputes and refactoring retain
their existing constrained replacement contract. Ambiguous test targets fail closed.
Malformed or unauthorized role submissions in the current focused lifecycle receive the
existing bounded correction and then block without subdivision. Actual functional failures
retain the existing recovery path. Historical test_design regression controls are unchanged.
No live qualification is claimed.

Invalid structured red evidence (including collection/import errors) and mechanically invalid design artifacts now block on exhaustion rather than asserting behavioural complexity. Independent semantic oracle rejection and actual implementation failure remain eligible for bounded behavioural recovery.

### Focused semantic oracle review

The ordinary oracle commission returns three strict booleans and one reason, not a findings array or self-assigned trace. The controller binds that decision to current selected test source, exact selectors, observed red outcomes and absent approved source paths. An accepted red state and missing prospective implementation are expected; they do not prove a semantic defect or a correct oracle. Every negative decision must identify a real commissioned test method, and remains a binding veto. The controller never converts a negative into approval. Ordinary oracle correction exhaustion restores the pre-test checkpoint and blocks without subdivision. Invalid oracle reports also restore that checkpoint. The separate post-implementation oracle-dispute contract retains exact failing-selector and requirement evidence; its repair phase has an explicit full-file schema. Focused test additions reject known dynamic-loading and eval/exec constructs before execution. This is a conservative structural check, not a sandbox or proof of executability. Actual functional implementation failures retain bounded subdivision.
