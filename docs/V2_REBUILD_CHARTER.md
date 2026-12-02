# Hephaestus V2 — deterministic engineering framework

Status: approved architectural direction, implementation and qualification pending.
This is the governing rebuild charter, not a statement that the V2 runtime exists.
Supersedes the autonomous artifact-producing role architecture for the V2 delivery path.
PR #6 is a failed live qualification experiment, not an accepted implementation.

## 1. Decision

Hephaestus owns the engineering lifecycle. A reasoning provider answers a bounded,
typed question only when the framework cannot resolve it programmatically.
A provider never controls workflow transitions, file writes, paths, acceptance,
verification commands, trace identifiers, registry serialization or retry policy.
An LLM can propose novel logic and design, but its proposal is not an authoritative artifact.
Deterministic means identical validated inputs, policy and reasoning decisions yield
identical framework actions; it does not mean model inference is deterministic.

Keep the five distinct reasoning responsibilities (Specificator, Architect, Tester,
Developer, Reviewer), with independently commissioned contexts and criteria.
Retain one configured inference model via RackAI Shared Bridge (Maxi-Brain); no new model,
host, scheduler, agent or external paid dependency. PI is an adapter, not the architecture.
All GPU operations remain behind RackAI. No direct writes or tools for reasoning providers.

## 2. Evidence motivating the rebuild

PR #6 final tested revision: 0ab4daa98b1afad9faf307874305f802b8345e52.
524 tests passed at 93.20% branch-inclusive coverage, but three fresh live campaigns
all blocked at test design. All five parseable Tester submissions used prohibited
dynamic module loading; one further submission was malformed JSON. No live Developer
commission, completed behaviour or accepted manifest resulted in these three runs.
Across the three latest sets of three runs (491e33e, 48f519e, 0ab4daa), no accepted
campaign or Developer commission occurred. Earlier scaffolding improvements enabled
three structured red checks, but the Reviewer then blocked. Prompt refinement
alone did not solve delivery mechanics. Preserve the PR, its branch and its evidence.
See https://github.com/Tommyboyjedi/Hephaestus/pull/6#issuecomment-7306168145.

## 3. Responsibility and authority

| Capability | Deterministic framework | Reasoning service |
| --- | --- | --- |
| Requirements | Pin task, exact request spans, IDs, hierarchy, coverage and scope | Interpret intent, identify ambiguity, propose minimal observable behaviours |
| Architecture | Inventory existing symbols and contracts; validate references; render registry, interfaces, signatures, scaffolds | Select patterns, dependencies, responsibilities and design intent |
| Tests | Bind approved symbols, render imports, guards, test identities and code; execute trusted tests | Select discriminating scenarios, expectations and complex test logic |
| Implementation | Render approved class/module structure; validate edits; apply typed changes | Supply nontrivial business logic and novel implementation decisions |
| Review | Supply actual candidate/test source, results and objective policy findings; bind verdict and evidence | Independently assess semantic adequacy, correctness and remaining design risks |
| Delivery | Checkpoints, budgets, retry classification, state transitions, acceptance and audit | Explain genuine uncertainty or propose smaller behaviours when commissioned |

Use typed Protocol boundaries, immutable dataclasses, dependency injection and composition.
Providers may be rules, humans or LLMs under identical contracts; only Maxi-Brain is
authorized for the current live model qualification. Avoid making a second LLM call
for a deterministic answer. Preserve independent Reviewer vetoes; a green suite is
necessary but insufficient. Do not equate role separation on one model with statistically
independent judgments.

## 4. Contracts and artifact construction

Each reasoning commission has one purpose, bounded relevant evidence, a strict typed
answer, an explicit failure/ambiguity result, and a deterministic validation boundary.
Use task-specific contracts rather than an unrestricted generic agent envelope.
Only the framework allocates stable identifiers and binds provenance. Model input never
grants itself authority. No model-produced registry JSON, source paths, import plumbing,
test wrappers, trace objects, or full-file replacements where a narrower typed change suffices.

Build a catalog of approved symbols from verified existing source and validated architecture
plans, using exact module paths, public names, types and binding provenance. Missing
prospective modules are represented separately, not fabricated as existing source.
Resolve references deterministically; ambiguous or unauthorized references fail closed.

Test generation has two supported modes:
1. Structured scenarios: typed values, approved callable/symbol references, actions and
   expectations. Use a trusted reference operation if the task explicitly specifies one.
2. General behavioural logic: bounded executable statements for legitimate behaviours
   beyond structured scenarios, with framework-supplied symbol bindings and imports.

Neither mode delegates import machinery, test path/class/method identity or absence guards
to the model. Render the original task's required semantics, including a specified
find_spec existence assertion if required, without hardcoding LowerFormatter or this fixture.
Validate symbol resolution, syntax, scope, protected paths, unsupported loading and
preservation of existing tests before execution. Static checks do not prove safety or
semantic correctness. Do not silently rewrite assertions, choose a guessed expectation,
or claim unrestricted Python can always be validated. Unsupported cases block explicitly.

## 5. Lifecycle

1. Pin Git revision, authority documents and request; isolate candidate; verify baseline.
   Audit whole repository; obtain one explicit normalization preapproval when necessary.
2. Ground and freeze the smallest independently meaningful behaviours by default.
3. Commission design intent only for one leaf; validate and materialize authorized contracts.
4. Commission test semantics; render framework-owned executable tests; preserve existing bytes.
5. Verify structured red outcomes (or legitimately already-satisfied green) in disposable views.
   Check exact commissioned tests and unchanged baseline; collection/import defects are not red.
6. Independent oracle judgment on actual test code, requirement and controller-verified facts.
   Expected missing implementation/red failures alone cannot justify a veto.
7. Freeze approved tests; commission implementation logic; materialize authorized changes.
8. Verify green including completed siblings; incrementally repair one compliance finding at
   a time without weakening functionality. Independently re-review changed test oracles.
9. Independent final semantic assessment of actual code/diff and complete verification.
10. Close every parent against its original requirements and combined children; run integrated
    verification and full mandatory quality gates. Only then record accepted manifest.

A genuine oracle defect returns to test semantics; exhaustion blocks and restores checkpoint.
Mechanical/schema/authority failures are not evidence of behavioural complexity.
Two genuine eligible implementation failures can trigger a bounded Specificator subdivision;
the parent remains binding. A failed gate cannot be converted into approval by retrying an
unchanged candidate. Escalate ambiguity instead of expanding scope or weakening requirements.
Never merge, deploy or publish accepted artifacts automatically.

## 6. Engineering requirements

Python 3.14; SOLID and polymorphism; composition over inheritance; one class per file,
classes <=100 physical lines, methods <=2 substantive parameters, typed interfaces and
immutable data/config records, no free functions or module-level state, no public dict I/O.
Keep ENG-001–022, architecture registry and protected policy, mandatory Ruff, strict mypy,
pytest with >=90% branch-inclusive coverage, Gitleaks and shared architecture/duplication gates.
Maintain secure execution/isolation assumptions: candidate code executes only in approved
disposable verification environment; AST restrictions are not a security sandbox.
Use explicit capability boundaries and negative tests rather than broad exceptions.

## 7. Implementation sequence (each phase has a testable exit)

- [ ] V2-01: Establish typed reasoning ports, deterministic controller state machine,
  authority and transition tests. Make legacy path explicit; no silent fallback.
- [ ] V2-02: Inventory and classify reusable PR #6 infrastructure. Selectively transplant
  verified snapshot, policy, verification, journal, hierarchy, checkpoint and quality
  components with regression evidence; do not merge the failed PR wholesale.
- [ ] V2-03: Implement approved symbol catalog and deterministic design/registry rendering.
  Exercise existing and new symbols, ambiguity, conflicts, unauthorized references.
- [ ] V2-04: Implement structured scenario and general logic test rendering, import/guard
  construction, assertion preservation and verified red gates. Test Unicode, empty input,
  dependency interactions, multiple modules and already-satisfied behaviours. No fixture hacks.
- [ ] V2-05: Implement independent semantic oracle, typed implementation changes,
  cumulative green verification, bounded refactoring and recovery.
- [ ] V2-06: End-to-end scripted qualification including failure injection, rollback,
  parent closure, final veto, no source changes after test freeze, and no acceptance
  on failure. Test at least one substantially different fixture.
- [ ] V2-07: On exact CI-qualified revision, operator-approved live qualification: three
  fresh independent runs of the original pinned fixture with identical model and runtime,
  report every result; then a distinct fixture to test generalization.
  Require 3/3 accepted manifests on original fixture and successful independent checks
  on distinct fixture before claiming V2 qualified. Report all token/call/time costs,
  completed behaviours, failures and stage reach; no hidden retries or post-run repairs.

Qualification comparisons must be at equivalent functional progress; lower tokens
from stopping earlier are not an improvement. The test corpus is not the product
architecture. Do not change the pinned task to make the benchmark easier.

## 8. Version boundary

New branch starts from main; PR #6 remains closed, unmerged, and available for
selective reuse. Keep the existing released version and executable path unchanged
until the replacement is qualified. V2 is a new architectural generation,
not merely renamed prompts. This charter is the initial rebuild deliverable.
No deployment or live inference is authorized by opening this PR.

## First implementation slice: deterministic leaf replay

`Composition.replay_v2_leaf` consumes immutable, controller-originated gate observations and returns the complete lifecycle state history. It is a pure replay kernel, not a live workflow or a verifier. Its inputs are not model outputs, are not yet authenticated against a journal, and must eventually be constructed by trusted operations. A leaf_verified result is not global acceptance. No CLI path invokes V2 yet; legacy execution is unchanged. The kernel requires exact ordered gate identities, preserves test freeze identity, requires explicit checkpoint restoration, distinguishes oracle correction exhaustion from genuine functional implementation failure, and rechecks red/oracle and green after compliance. Invalid/mechanical events currently fail closed after rollback; bounded mechanical correction and integrated multi-leaf orchestration will be implemented in later slices. This slice does not yet introduce model adapters or generate artifacts.

## Second implementation slice: symbol resolution and test compilation

`Composition.v2_symbols` deterministically builds stable, commission-local IDs from a trusted
set of validated class declarations. Existing symbols must match the verified source manifest,
including read-only dependencies outside the writable source scope. Prospective symbols must
be absent from that manifest and have exact approved writable paths and declared methods.
The import root is explicit, never guessed or chosen by the reasoning model.

`Composition.compile_v2_tests` consumes typed call scenarios (constructor arguments, public
method, arguments and finite scalar expected result) or general assertion-bearing logic plus
approved symbol IDs. It generates ordinary local imports and controller-selected find_spec or
file-existence guards, a typed pytest class/method structure, and exact selectors. It compiles
without executing or writing the candidate. Existing original test files are forbidden;
append-only campaign additions require exact previously accepted test bytes, and identity
collisions are rejected. The controller must apply the result through a later authorized
workspace adapter and establish structured red and independent oracle evidence before approval.

Current limitations: the test target, declarations, approved import root, expected-guard
policy and verified manifests are trusted caller inputs, not yet derived by a live design
or integrated campaign. The compiler does not yet support all Python dependency/import
layouts, adding a new class to an existing module, async methods, arbitrary fixture injection,
complex structured values or trusted-reference expectations. General test logic has basic AST
checks, not a proof of semantics or a security sandbox. It requires the later isolated test
execution, independent oracle and mandatory compliance stages. No model adapter is wired yet.
Automated tests exercise original smoke Unicode/substitution cases and a distinct numeric
constructor/method fixture with real pytest red and green runs; CI results remain the authority.

## Third implementation slice: deterministic design substitution

`Composition.compile_v2_design` takes a semantic choice of an existing registered implementation
and a new class name. The controller supplies an exact approved absent source path, explicit
package root and verified manifest. The compiler checks the registry and selected existing
implementation, Protocol and consumer source bytes, preserves existing entries and derives
the new binding by substitution. It extracts the existing Protocol's typed method signatures
and returns a prospective symbol declaration and a deferred implementation scaffold.
It does not write or execute files. Do not materialize the scaffold before red verification;
it is a template for the implementation stage, not a feature implementation. The registry
proposal retains the existing exception set and cannot override requester protection.

This first design capability is intentionally narrow: single-package, existing structural
Protocol, ordinary synchronous public methods, builtin type annotations and no default,
variadic or keyword-only arguments. It does not yet support new Protocol/consumer design,
custom annotation imports, arbitrary dependency graphs, or a live design provider. Unsupported
cases fail closed; no hardcoded fixture names. The original smoke task remains unchanged.

## Fourth implementation slice: deterministic implementation compilation

`Composition.compile_v2_implementation` accepts the controller-owned deferred design artifact
and one typed method-body proposal per approved method. The compiler preserves the exact class,
path, methods and signatures, normalizes and compiles the AST, rejects missing, duplicate or
foreign method identities, and does not permit imports, helper definitions or known dynamic
execution constructs in this initial subset. It does not write or run code. A combined regression
exercise constructs a registry, compiles tests, runs real red pytest, fills the scaffold, then
runs real green pytest and the full architecture audit without changing the test bytes.

This is not yet a running V2 campaign: callers still supply approved manifests, design choices
and semantic decisions, and the combined regression uses scripted method logic. Actual workspace
application, journal-bound gate events, role-specific reasoning providers, trusted-reference
expectations, independent review, incremental refactoring and global acceptance remain to be
integrated. The implementation compiler is currently restricted to a new approved class with
existing Protocol signatures; imported dependencies, constructor design and changes to existing
source are not implemented. AST validation is not a security sandbox or semantic proof.

## Fifth implementation slice: structured verification evidence

The new V2 verification controller runs trusted pytest commands in disposable, manifest-checked
execution views and journals actual command results, parsed test identities and candidate hashes.
The canonical candidate must remain unchanged. V2 parses a bounded JUnit report without executing
model-provided parsing logic. The deterministic judgment compares the exact baseline identities
plus commissioned selectors against observed outcomes. Missing, unexpected, duplicate, skipped,
collection-failing or non-assertion cases are invalid; baseline regressions cannot constitute valid
red evidence. A genuine assertion failure in structured green verification is a rejection rather
than an invalid delivery. Zero exit with all expected tests passing supports already-satisfied red.

This selectively reimplements the verified PR #6 pytest evidence mechanism with stricter
baseline completeness and conservative skip handling. It assumes trusted pytest configuration,
operator-approved verifier isolation and class-method identities; parametrized scenario generation
and pre-existing skipped tests are not supported in this initial subset. The evidence record
is not an OS sandbox or a cryptographic attestation from an untrusted runner. No role may
supply a gate outcome or a pytest result. Live reasoning and lifecycle integration remain pending.

## Sixth implementation slice: typed reasoning wire boundary

The V2 reasoning codec accepts an externally selected commission kind and one strict JSON reply.
Design replies select an existing binding and class name. Test replies carry a bounded scenario
array with explicit call/logic variants. Implementation replies carry unique method identities
and their bodies. Oracle replies carry three independent semantic booleans and one reason.
The decoder rejects duplicate JSON keys, cross-role schemas, extra authority fields, malformed
JSON, nonfinite scalar values and incorrectly typed booleans. It does not interpret model output
as a gate event or grant file authority. Each decision must still be validated by its respective
compiler or semantic acceptance boundary. Automated tests connect decoded design, test and
implementation decisions to their actual compilers and exercise negative schemas.

This is the wire boundary only, not a PI integration or a complete campaign. The current
composition exposes the codec and independently callable deterministic components. A later
controller must issue bounded typed commissions with verified context, bind oracle judgments
to actual selectors and manifests, apply generated artifacts, persist gate observations and
manage recovery. No provider invocation, approval of an oracle decision, global acceptance or
model capability claim follows from successful decoding. Specificator and final review contracts,
new-interface design, trusted reference expectations and integrated qualification remain open.

## Seventh implementation slice: integrated single-leaf controller

`Composition.run_v2_leaf` connects the typed reasoning gateway, design/test/implementation
compilers, manifest-bound artifact writer, real structured pytest verification, independent
oracle and final-review decisions, structural compliance and deterministic lifecycle kernel.
The caller supplies a pre-approved leaf, exact absent source/test targets, pinned manifest,
existing symbol declarations, disposable candidate, fresh external journal, trusted verifier
and typed transport callback. The callback receives only a bounded commission and returns raw
JSON; controller-owned phase identity determines decoding. The controller journals commissions,
raw replies, actual gate observations and events; the resulting state can be replayed independently.
Only exact approved artifacts may be written. The controller freezes all candidate bytes except
the prospective source target after test approval. Correction restores a verified checkpoint;
unchanged oracle vetoes and unchanged rejected implementations cannot be re-commissioned or
reverified. Two distinct genuine implementation failures request subdivision, not acceptance.
Ordinary semantic oracle exhaustion blocks. Exceptions abort and restore the pinned baseline.

This is a restricted single-leaf integration, not the complete campaign. It supports the existing
Protocol substitution compiler only; the Specificator, new-interface design, trusted reference
expectations, bounded mechanical correction, actual incremental refactoring, parent closure,
mandatory integrated quality gates, global accepted manifest and live PI transport are not wired.
Structural compliance here means the existing syntax/package/architecture validators, not the
full final quality gate. Leaf verification is explicitly not global acceptance. The callback is
a trusted transport implementation, not a sandbox; isolated verification and external process
controls remain required. Scripted regression scenarios exercise real baseline/red/green pytest,
checkpoint recovery, oracle veto, implementation failure, final veto, malformed responses and
attempted mutation. No legacy CLI route or deployment changes.

## Eighth implementation slice: grounded Specificator and specification review

`Composition.specify_v2` commissions semantic Given/When/Then proposals referring to exact,
controller-allocated requirement span IDs. It partitions the original task into nonblank
paragraphs with character offsets, preserves every nonwhitespace character and records the
original task digest. The framework allocates behaviour IDs, resolves exact excerpts, rejects
unknown or duplicate references, empty/duplicated scenarios, conflicting context classification
and uncovered paragraphs. Constraints may overlap behaviour references when the same paragraph
contains both. Context-only classification is explicit. An independently commissioned Reviewer
assesses completeness, fidelity and minimality before the specification may freeze. Negative
review blocks; the controller does not infer that syntactic paragraph coverage proves semantic
coverage. The original smoke task is used unchanged in scripted specification regressions.

This does not yet allocate approved work packages, schedule multiple behaviours, close parent
requirements or support behaviour subdivision within a shared artifact. Paragraph spans are
not atomic requirements; semantic interpretation and the review remain model responsibilities.
The scripted review is a test of authority and orchestration, not a proof of model competence.
The current response array limit is six items per collection, and larger specifications block
until bounded partitioned commissioning is implemented. No live model or deployment changes.

## Ninth implementation slice: campaign work packages

`Composition.plan_v2_campaign` accepts a frozen specification, operator-approved ordered
source/test pairs and typed behaviour-to-target assignments. It allocates work-package IDs,
validates exact path authority, rejects overlapping targets, missing/duplicate/foreign
behaviours and unused targets, and preserves each original behaviour and requirement reference
inside the assigned package. Multiple behaviours may share one class and test file without
being collapsed into a single behavioural identity. Multiple distinct target pairs are supported
by the planner. The planner is pure; it performs no file writes or reasoning calls.

Assignments and exact path pairs are currently trusted operator inputs; no live architectural
assignment commission, dependency scheduler or multi-behaviour executor is connected yet.
The planner does not prove that a grouping is semantically appropriate, authenticate the frozen
specification record, or claim that a package is verified. Shared-artifact execution must preserve
individual oracle/verification evidence, and later global review must still evaluate constraints.
The original smoke specification is deliberately grouped under one source/test pair in tests.

## Tenth implementation slice: shared-artifact behaviour execution

The existing transactional leaf controller now accepts a bounded ordered group of related
behaviours sharing one operator-authorized new class/test pair. It compiles the design once,
commissions each behaviour separately for test scenarios and appends generated methods only
against verified provisional bytes. Combined structured red and green runs retain the exact
baseline identities plus all commissioned selectors. Each behaviour has its own test slice
fingerprint, selector evidence and separate oracle/final review commission. A rejection remains
binding for that unchanged slice even if sibling test bytes change. The package freezes all
tests before the single shared implementation commission; any final veto restores the original
package baseline. A verified result explicitly lists the behaviour IDs; no global acceptance
is granted. Tests construct an approved work package from the unchanged smoke request and
exercise three behaviours, oracle correction, an unchanged veto with changed sibling, and
final veto against real pytest.

This is grouped execution for one new-class package, not the complete multi-package campaign.
The caller still translates the trusted plan into a leaf request; full requirement/constraint
context and global closure are not yet wired. Red/green results share one actual run, and the
package state machine handles whole-package recovery rather than independent per-behaviour
implementation retries. Correction currently regenerates the provisional package tests and
re-reviews them; approved tests are only frozen once all oracles pass. Slice fingerprints are
exact rendered bytes, not a proof of semantic equivalence. Actual incremental refactoring,
full quality gates, existing-source modifications, broader design, PI and live qualification
remain open. The scripted fixture's three behaviours are illustrative, not proof that the
original full task was semantically decomposed completely.

## Eleventh implementation slice: campaign-level execution and acceptance

`Composition.run_v2_campaign` freezes a grounded specification, validates operator-supplied
work assignments, executes sequential new-class packages through the existing transactional
controller, and verifies that completed source/test bytes are retained. The next package
starts from the prior verified manifest, so its baseline and cumulative test runs include
previously delivered behaviours. A separate integrated quality phase executes the mandatory
quality plan (Ruff, strict mypy, branch coverage and Gitleaks) and requested verification
commands in disposable manifest-checked views at baseline and after delivery. A final
campaign review receives the original task, frozen specification/plan, actual changed
artifacts, package evidence and actual integrated quality results. Only a complete set of
verified behaviours, passed quality gates and positive campaign review can produce a
candidate-bound accepted manifest. Negative package/global decisions restore the original
campaign baseline; exceptions abort and restore it as well. Leaf commissions include the
frozen campaign context. Tests exercise a distinct two-class task with actual verification
commands, second-package veto and whole-task veto, plus rejection of a stale candidate.

This is a restricted campaign entry point, not live qualification. Assignments and approved
paths remain operator inputs. It does not yet support dependency scheduling beyond supplied
order, new Protocol design, general existing-source edits, automated subdivision, incremental
compliance repair, complete PI integration or a resumable journal. Baseline quality is checked
after specification/planning but before artifact delivery. The mandatory quality gate can
reject structurally correct generated artifacts; it cannot yet repair them. This slice is
qualified only once its exact-head CI succeeds. Scripted semantic reviews do not establish
actual model competence. The original smoke task and legacy CLI are unchanged.

## Twelfth implementation slice: bounded source compliance repair

The source compliance stage can now commission a dedicated method-body repair for one
ENG-006 conditional-branch or ENG-002 class-length finding in the current new source module.
The approved scaffold, actual implementation, selected finding and frozen test bytes are
provided as evidence. The controller compiles the response, requires exactly one changed
method, checks it in a disposable copy, and requires the complete architecture finding
multiset to lose exactly the selected finding with no additions. Only then may the
controller replace the authorized new source artifact, with all other bytes unchanged.
Each successful repair returns through structured green verification before another
compliance check; unchanged/no-progress repairs block, as do functional regressions.
The latter are not counted as genuine implementation failures for subdivision. A maximum
of six source repairs is permitted in the default live controller policy; the replay kernel
records the repair count and requires the recheck ordering. Independent final semantic review
still applies after all repairs. Regression cases cover one repair, two sequential repairs,
no progress, and a repair that removes a structural defect but breaks the frozen test.

This is the first restricted refactoring capability, not a general refactoring engine.
It supports only method-body edits to the newly generated class, not changes to frozen
tests, existing source, interfaces, signatures, or the registry. Test compliance repair,
Ruff/mypy/coverage-driven repair, decomposition and broader architectural normalization
remain outstanding; unsupported defects block without bypassing a gate. The source repair
checks structural findings and actual test outcomes, not full semantic equivalence.

## Thirteenth implementation slice: automatic bounded subdivision recovery

A campaign can recover a single-parent package after exactly two distinct eligible structured
green assertion failures and verified rollback to its package baseline. The Controller retains
the actual original approved registry/scaffold, test bytes and selectors, frozen manifest hash,
last structured failure, and both rejected implementation source hashes. A bounded Specificator
commission proposes two or three children referring only to the parent's requirement IDs;
the Controller allocates hierarchical child IDs and rejects duplicate or restated scenarios,
foreign references and incomplete requirement coverage. A separate semantic review must approve
completeness, fidelity and minimality before the package can retry. The retry restores the exact
original registry and parent test bytes, appends separately commissioned child tests, verifies
red and oracle evidence for all, and requires cumulative green and independent final review
of the parent and every child. Prior rejected source bytes are forbidden, even though adding
child tests changes the full candidate hash. Only a verified parent and all children may close
subdivision; the accepted manifest explicitly records root behaviours and child IDs. Failure
or veto restores the campaign baseline. Previously delivered packages remain intact during
recovery. Tests exercise second-package recovery, preserved parent tests and earlier test
results, review veto, exhausted children, scope expansion, parent restatement and repeated
rejected source.

This is deliberately one subdivision round for an unambiguous single-parent package, not
recursive autonomous decomposition or independently implemented child artifacts. The children
still share the original class and one combined implementation commission; recovery adds
smaller semantic objectives and tests but does not expand source authority. Multi-parent
failure attribution, broader architectural decomposition, semantic equivalence detection,
mechanical correction, full refactoring and live PI qualification remain open. The scripted
review tests validate the control path rather than proving the model will propose sound splits.

## Fourteenth implementation slice: provisional test compliance repair

The Controller can now repair an ENG-006 conditional-branch finding in a generated test method
before test freeze. It selects the exact finding and method from actual syntax inspection, commissions
only the method's scenario logic, and reconstructs its approved imports and absence guards using
its existing symbol catalogue. The compiler preserves assertion expressions and import/guard ASTs,
method identities and all other source bytes, recalculates behaviour test-slice fingerprints, and
requires the complete test finding multiset to lose exactly one finding without additions. The
controller then repeats structured red verification and requires every individual test status to
match the preceding verified red, not merely the aggregate exit code. Independent oracle review
runs again before returning to compliance, and the tests freeze only when all findings are cleared.
A maximum of six repairs is permitted; no-progress, changed assertions, foreign methods, changed
red outcomes or invalid evidence block or abort and restore the original candidate. The regression
suite exercises one/two repairs, unchanged findings, changed red outcomes and authority violations.

This is a restricted generated-test method repair, not a proof of semantic equivalence: expression
preservation does not establish that local values/control flow remain semantically correct, so the
independent oracle is still binding. Subdivision recovery tests remain byte-preserved and cannot be
repaired by this capability. Existing tests, frozen tests, unsupported structural findings, actual
Ruff/mypy-driven repairs, new-interface design and live PI qualification remain outstanding.

## Fifteenth implementation slice: structured Ruff and mypy compliance repair

The provisional test compliance stage now runs the mandatory Ruff configuration on the
commissioned test file; the source compliance stage runs the repository-wide mandatory Ruff
and strict mypy commands. Machine-readable diagnostic outputs are collected in disposable
manifest-checked views, journaled with the exact command and candidate fingerprint, and parsed
with bounded, fail-closed validation of exit codes, paths, locations and diagnostic records.
Findings are keyed by tool, pinned file, enclosing method, rule and normalized message, so
line movement does not disguise a remaining issue. Module-level or external findings cannot
authorize generated method-body edits. Both structural and static findings participate in the
same exact multiset decrement check for a staged repair. Test repair retains assertions and
imports/guards and repeats red/oracle; source repair preserves frozen tests and scaffold and
repeats green. Both remain subject to the existing repair budgets and independent review.
Tests exercise real Ruff unused-variable findings and mypy assignment findings individually
and together, provisional test lint, a repair that introduces a different finding, and a
repair-induced functional regression. Diagnostic-reader tests reject invalid output, foreign
paths, contradictory exits, unsupported severity and oversized evidence.

This supports only method-body-repairable diagnostics in authorized generated artifacts.
Mypy is not run before implementation because prospective imports cannot yet resolve; tests
are linted before freeze and the final campaign still runs all mandatory quality commands.
The normalized finding identity is not proof of semantic equivalence, and raw locations remain
in the journal. Unsupported analyzer output/diagnostics block. Existing source or test edits,
import and signature repair, new interface construction, coverage-driven repair, general
normalization and live PI qualification remain outstanding. No live model or deployment changes.

### Slice 15 qualification correction

CI exposed the mandatory mypy invocation's exact benign /dev/null configuration warning in
merged stdout/stderr. The diagnostic reader now accepts that single known line only and
still requires all other nonblank lines to decode as JSON, with consistent exit status. Raw
output remains journaled. Generated imports are sorted deterministically and separated from
scenario statements. Scripted branch-repair examples now use distinct branch bodies rather
than artificial repeated/constant statements, preserving the intended ENG-006 test without
incidental lint defects. Failed repair diagnostics include actual before/after findings.

### Slice 15 import canonicalization correction

After fixing mypy's known configuration warning, CI passed 552 tests and 93.13% branch
coverage; three shared-package scenarios still failed on Ruff I001 in the compiler-generated
multi-import block. Import ordering belongs to deterministic tooling, not a model commission.
The package compiler now normalizes only generated test imports using Ruff I001 safe fixes
in a disposable, manifest-checked copy, before fingerprinting or red/oracle verification.
The Controller rejects any change outside the commissioned test, changes to prior appended
bytes, or changes to the AST other than permutation of contiguous import statements.
Later provisional test-body repairs retain the exact canonicalized import/guard prefix.
The normal full Ruff gate remains in effect; dedicated tests run Ruff on the actual generated
multi-import artifact and inject assertion/file/tool failures. No lint suppression or policy
weakening is permitted.

### Slice 15 stable prospective import classification

CI at ca9e9c0 passed 556 tests, including the direct import normalization regression,
but three shared-package cases still blocked after implementation on I001. The new
source file can change Ruff's import classification after the tests are frozen. The
compiler now places verified existing imports before the absence guard, then emits each
prospective import immediately after its own controller-generated guard. The guard
separates the prospective import from the ordinary import block, so classification
changes cannot cause mixed import grouping to change at green. Existing import sorting
remains deterministic and the I001 normalization stage remains constrained. The actual
Ruff regression now checks the same immutable test bytes both before and after adding
the new implementation, with full repository lint after source creation. The compiler
regression verifies the guard/import ordering. No original task, gate, frozen-test
policy or acceptance expectation is weakened. Exact-head CI is required to confirm.

## Sixteenth implementation slice: new Protocol and constructor-injected composition compiler

The existing V2 design entry point now accepts an optional typed composition plan. The
operator-approved target remains a new implementation of an existing verified contract;
two additional explicitly approved absent files authorize a new structural Protocol and
its concrete implementation. The semantic intent provides distinct new class names and
one public dependency operation name per inherited contract method. The compiler derives
the method signatures from the verified existing Protocol, constructs the new Protocol,
deferred implementation scaffold, and a deterministic constructor-injected consumer whose
methods delegate through the new abstraction. Both registry bindings are generated from
verified identities and real typed consumer sites. Existing bindings, source and tests remain
unchanged. All names, package classifications, paths, policy scopes, absence, import roots,
method mappings and file/class limits are validated before returning artifacts; no files
are written by the compiler. Existing method-body implementation compilation can fill the
new service scaffold without providing the consumer or Protocol source to the Developer.
The regression test compiles a composed LowerFormatter/UnicodeNormalizer/TextNormalizer
fixture, demonstrates assertion-based red with both new classes absent, applies the compiled
artifacts in a disposable candidate, checks real architecture/Ruff/mypy/pytest and frozen
test bytes, and exercises unauthorized plans without writes.

This is a deliberately bounded compiler capability: it derives a new dependency contract
from an existing verified public method shape, rather than inventing arbitrary signatures,
constructors, multiple dependencies or existing-consumer modifications. It is not yet a
multi-artifact leaf/campaign transaction or a new Architect wire schema; the composition
plan is explicit typed input, and only the isolated compiler integration test applies its
artifacts. Next: integrate exact multi-file authority, semantic design commission and
transactional delivery with red/oracle/green, then broaden the contract type language and
existing-source normalization. No Rack/Sidecar/model calls or deployment changes.

## Seventeenth implementation slice: transactional composed work packages

A work target may now carry an explicit operator-approved pair of auxiliary paths for a
new Protocol and dependency implementation. All four package artifact paths must be unique
across the campaign, absent at intake and within policy. The typed COMPOSITION_DESIGN wire
commission supplies only the selected existing binding, consumer name, new Protocol and
implementation names and public operation mapping; it cannot supply paths or raw files.
The Controller compiles and journals the design, writes the exact authorized registry,
Protocol and deterministic consumer during DESIGN, and checkpoints those bytes. The new
concrete dependency remains absent for red, and only its method bodies may be implemented
or refactored. The test catalogue exposes the verified consumer and prospective dependency;
red must establish an actual failing selected test rather than already-satisfied evidence.
The frozen fingerprint excludes only the commissioned dependency path, so the Protocol,
consumer, registry, preceding packages and tests remain pinned through implementation,
repair, rollback and final review. Recovery seeds retain the full composed design. The
independent oracle receives compiled composition artifacts; final review receives actual
source of both composition artifacts and dependency. Global delivery requires the exact
added file set and previous bytes, followed by all mandatory quality and acceptance gates.
Original baseline test failures on green now fail closed instead of counting as eligible
behavioural failures. Scripted two-package campaign tests cover success, implementation
retry, dependency Ruff repair, local/global veto and invalid/foreign Architect output.

This supports a new single-dependency composition derived from an existing verified
contract, not arbitrary new signatures, existing source changes or multiple dependencies.
The operator still approves file paths and behaviour-to-package assignment. Composed
subdivision is wired through the same seed recovery but not independently live-qualified.
No deployment or model calls; actual model competence remains unverified.

## Eighteenth implementation slice: existing registered method delivery

A work target may explicitly authorize an existing registered class and a nonempty set of
its public synchronous methods, mutually exclusive with new composition authority. The
operator chooses the exact existing file and method set, so the Controller does not ask
an Architect to invent a replacement contract. It validates pinned original registry and
source bytes, existing binding identity and approved policy scope, and journals a read-only
design. The existing source remains present and unchanged at red. The Tester receives the
verified class catalogue and exact method authority; the new test file must demonstrate a
genuine selected assertion failure while all original tests pass. The Developer supplies
only approved method bodies. The compiler splices each body into its original source span,
retains all surrounding bytes and verifies the complete resulting AST. The writer also
independently masks only approved body spans and compares the remaining source bytes before
accepting an existing-source replacement; registry edits remain prohibited in this mode.
Frozen tests, prior packages, original contract and registry bytes remain pinned. Actual
Ruff/mypy/architecture findings may be repaired through the same bounded method-only path.
Retry restores the original implementation checkpoint; an original regression or independent
review veto blocks and restores the campaign baseline. Global acceptance verifies exact added
files and the changed commissioned source while preserving all other prior bytes.

New actual campaign regression cases cover success, retry, Ruff repair, local/global veto,
original test regression, already-satisfied red and a foreign method. Compiler/write tests
cover byte preservation, invalid class/method/path authority, stale evidence and independent
rejection of signature, sibling, comment and registry changes. Existing source mode requires
an absent approved new test file; no append to original test files, import or signature changes,
new methods or existing-consumer redesign. Existing-source subdivision is wired but not
independently qualified. General legacy normalization, broader contract language, PI and live
qualification remain outstanding. No Rack/Sidecar/deployment or live model operations.

## Nineteenth implementation slice: pinned normalization intake

Before any feature reasoning commission, the campaign must assess its pinned original
baseline against the full mandatory quality plan. Actual structural findings or failed
quality commands now produce a typed assessment with journal evidence rather than allowing
feature work to proceed. When intake is noncompliant, the Controller additionally captures
structured original pytest evidence, records whether the original tests are green, and
returns a nonaccepted campaign result carrying a normalization-needed record. The record
binds the candidate fingerprint, policy digest, actual findings, test cases and hashes
of the underlying evidence files into one approval fingerprint. No normalization permission
or source authority is inferred from this fingerprint. A broken original test baseline is
reported separately and blocks normalization. The candidate is restored and no Specificator,
Architect, Tester or Developer is commissioned before successful intake. Final integrated
quality remains mandatory and any finding still blocks acceptance and restores baseline.

Regression cases exercise actual structural noncompliance, actual Ruff failure and a broken
original test baseline, asserting exact original manifest preservation, no model commissions,
no accepted manifest and reproducible evidence fingerprints. This is the approval intake
boundary, not yet normalization execution: approved scope, deterministic repair or typed
migration plans, independent behaviour-preservation review and creation of a qualified
normalized baseline remain the next slice. No live model or deployment changes.

## Twentieth implementation slice: approved method-level normalization transaction

A fresh campaign may carry a typed operator normalization approval: the prior intake record,
its external evidence directory and exact approval fingerprint, and an authorized registered
source path, class, single method and finding. The Controller re-runs intake, requires the
same candidate, policy, findings and original green test identities, and recomputes the prior
fingerprint against the actual evidence bytes before any repair commission. Stale, modified,
foreign or missing evidence cannot authorize a repair. This slice intentionally accepts one
ENG-006 finding attributable to one approved ordinary registered public method. The reasoning
provider supplies method logic only, via a separate normalization repair commission; the
existing pinned-source compiler preserves surrounding bytes, signatures and registry. The
change is staged in a disposable copy with exact manifest closure. The original tests must
pass with identical identities/outcomes, full mandatory quality must pass, and an independent
normalization Reviewer receives original/revised code, original tests and actual quality
logs. Only then is a normalized checkpoint captured and installed as the delivery baseline.
The original campaign checkpoint remains binding: a later feature veto or failure restores
pre-normalization bytes. The accepted manifest records original and delivery baseline hashes.
Regression scenarios cover accepted delivery, later global veto, fingerprint mismatch,
evidence tampering, policy drift, unauthorized method, original test regression, residual
noncompliance and normalization veto. No feature reasoning may precede successful normalization.

This is not general legacy migration. It requires an already registered class, one approved
method-level structural finding and an original green test baseline; no class extraction,
new registry entries, arbitrary imports, test migration, multiple findings or automatic
approval. Approval is trusted operator input, not a cryptographic signature or identity system.
The tests and independent semantic review do not prove equivalence for all inputs. Further
normalization strategies and live PI qualification remain outstanding.

## Twenty-first implementation slice: multi-finding normalization transaction

One explicit approval may now carry an ordered batch of distinct registered method targets.
The approved finding multiset must exactly cover fresh intake findings; duplicate method
authority, missing findings and oversized batches fail closed. The canonical candidate
remains untouched while repairs are compiled and applied in a disposable staged copy.
After each method repair the complete structural audit must lose exactly the assigned
finding with no additions, all original tests must retain identical passing outcomes,
and the manifest must preserve every other file. Each successful step journals its
before/after fingerprints, actual remaining findings and structured pytest evidence.
The final candidate still requires full integrated quality and independent whole-batch
semantic review with original and revised source for every changed path, before a
normalized checkpoint is installed. A later repair failure, normalization veto or feature
veto restores the original candidate, not an earlier partial repair.

Six added actual-tool campaign scenarios cover two-class normalization, global rollback,
missing and duplicate targets, second-repair regression and second-repair no progress.
The original single-finding cases remain unchanged in authority and expected outcomes.
This broadens one approval to multiple ENG-006 findings in distinct registered public
methods; it does not support arbitrary class extraction, signature/import changes,
unregistered legacy migration, repeated repairs in the same method or nonstructural
quality findings. Static quality is mandatory at the end of the batch; intermediate
step closure is structural plus original tests, not full Ruff/mypy per step.

## Twenty-second implementation slice: deterministic legacy registry adoption

An explicitly approved normalization target may now identify an unregistered existing
ordinary class, its source path, approved public method names and an existing registered
implementation whose Protocol/consumer binding is to be reused. The compiler resolves
exact source and Protocol identities in the pinned package, validates matching method
signatures and rejects registered/conflicting identities, unsupported contracts and
explicitly protected registry authority. It constructs one additional registry binding
from the existing verified binding; no model commission or source rewrite is needed.
Only architecture.json may change for this step, with all source and original tests
preserved. The actual complete audit must remove exactly the selected unregistered-class
finding, original tests must pass, full mandatory quality and independent whole-batch
review remain mandatory. Review includes both the unchanged class and old/new registry.
The same transactional rollback covers later failure or veto. Seven actual campaign
cases cover success, global veto, incompatible signature, wrong approved method,
unknown binding, explicitly protected registry and independent normalization veto.

This supports registration of an already structurally compatible ordinary class against
an existing supported Protocol and typed consumer; it is not arbitrary legacy migration,
missing-Protocol construction, concrete dependency rewrites, class extraction or proof of
semantic substitutability. Approval is explicit operator input. The deterministic binding
compiler does not infer a new interface or consumer. No live model or deployment changes.

## Twenty-third implementation slice: deterministic legacy dependency extraction

An explicitly approved normalization target can group the actual unregistered-class and
concrete-package-dependency findings and authorize a new absent Protocol, existing
implementation and existing registered consumer, including its precise constructor parameter.
The compiler derives supported ordinary public method signatures from the existing class,
validates the generated Protocol with the existing shape reader, replaces only the exact
concrete import and constructor annotation in the consumer, verifies the complete resulting
AST against those two authorized changes, and constructs the registry binding from the
actual injected receiver. The implementation and all other source bytes are preserved.
No normalization repair reasoning call is necessary. A staged multi-artifact write checks
exact approved paths, file presence and manifest closure for every write, followed by exact
finding removal, original tests, mandatory integrated quality and independent whole-batch
review, including the newly created file. Any failure or veto rolls back the original
candidate. Eight real campaign cases cover success, global rollback, missing finding,
wrong parameter or method, protected consumer, other concrete name uses and normalization veto.

This is deliberately restricted to a single existing ordinary implementation and a single
ordinary registered consumer with direct constructor injection, absolute simple import,
exact concrete type annotation and no other concrete name use. Built-in typed synchronous
method shapes only; no arbitrary class splitting, changing behavior, multiple consumers,
missing architecture registry, general legacy migration or automatic authorization. Further
migration patterns require additional qualification; PI and live model verification remain
outstanding. No deployment or model calls.

## Twenty-fourth implementation slice: V2 PI reasoning provider

The V2 campaign can now construct a shared PI reasoning transport from explicit trusted
operator configuration, with an isolated working directory, confirmed RackAI Shared Bridge,
canonical external provider extension checked against its approved SHA256, fixed provider/model
and explicit isolation wrapper. Every commission is a fresh print-mode process with sessions,
MCP, skills, default extensions, prompt templates, context files and tools disabled. The only
explicit extension is the approved RackAI transport. The role-specific system prompt supplies
the exact typed reply schema and separate semantic criteria for all fifteen commission kinds.
The payload consists of bounded controller-supplied evidence, not the live repository.
The existing V2 gateway retains strict decoding; invalid replies are not converted into
successful decisions. A single call budget is shared across specification, all leaves,
normalization, recovery and campaign review; subprocess failures and timeouts fail closed.
Each invocation records prompt and commission digests, exact supplied evidence, configured
provider/model, exit status, output bytes and elapsed time. Actual model identity and token
counts remain unknown absent independently observed bridge telemetry. No internal retry or
alternate model is introduced. Existing callable fixtures remain supported when explicitly
selected, never as fallback after a failed PI call.

Offline tests validate every prompt schema with the real codec, subprocess error/timeout/
oversize/malformed reply handling, configuration and extension authority, call budget and
an actual two-package campaign through a Python subprocess stub that validates PI arguments
and returns typed fixtures. This is not a real PI binary or RackAI model qualification.
The operator-supplied isolation wrapper is a trusted boundary, not a sandbox proof.
The old CLI is unchanged; a dedicated reproducible V2 smoke entrypoint, pinned original
fixture qualification and independent model/throughput evidence remain necessary.

## Twenty-fifth implementation slice A: explicit single-target benchmark authority

The single-target benchmark authorizes one source/test pair before specification, not a
guessed number of behaviour IDs. Explicit single-target mode binds every subsequently
frozen behaviour to that one target; it rejects multiple targets, mixed explicit
assignments and implicit authority. The ordinary multi-target assignment contract
remains unchanged. Tests cover exact assignment and three unauthorized cases.

The original smoke tree 9d00fba71b5ce7ae4add3b5efae20208dea12efc is verified
identical to the final PR #6 revision. Dedicated reproducible smoke entrypoint, live
runtime validation and independently correlated RackAI telemetry remain outstanding.
No model invocation or host change was performed.

### Slice 25B: pinned V2 smoke command

scripts/run_v2_smoke.py requires the exact checked-out Git revision and the unchanged
original smoke tree. It exports the committed fixture into a new external output path,
records the pinned baseline, policy and task hashes and defaults to preparation only.
Live execution requires explicit --execute-live, an operator runtime file, external PI
working directory, nonempty isolation wrappers and confirmed RackAI Maxi-Brain. The
V2 campaign is invoked directly rather than falling back to the legacy CLI.
The existing mandatory quality, rollback and acceptance gates remain in force.

Tests exercise offline fixture preparation, wrong revision, missing live runtime and
output reuse. The live entrypoint still needs dedicated subprocess-stub end-to-end testing
against the unchanged task, stronger runtime preflight, durable aborted-run summaries,
independent RackAI telemetry correlation and qualification aggregation. A local accepted
manifest does not constitute live qualification. No real PI or model invocation was performed.

### Slice 25C: executable original benchmark and durable failure evidence

The actual smoke CLI now runs the unchanged fixture with the V2 subprocess adapter and
a test-only deterministic PI stub. Three frozen behaviours cover Unicode/ordinary/empty
lowercase and Report substitution. Five cases exercise accepted delivery, independent
global veto, late PI process failure, malformed late PI response and preflight extension
digest rejection. All failures must restore the original manifest and must not emit an
accepted manifest. Runtime preflight checks canonical external mutually isolated paths,
explicit wrappers, approved extension digest and the configured Maxi-Brain identity.
An atomic status.json records campaign return or exception, actual candidate fingerprint,
rollback verification, call counts and wall-clock bounds; no token count or actual
model is invented. Per-call metrics now record UTC start/end for external correlation.
The subprocess stub is not live PI or independent model reasoning. Isolation wrappers
remain operator-trusted and an abrupt process/host kill cannot guarantee status.json.
Independent RackAI telemetry correlation and multi-run qualification remain outstanding.

### Slice 25D: independent telemetry and benchmark reporting

The read-only summarizer requires three distinct sequential original-fixture runs at
the same pinned revision, task, policy, baseline and runtime configuration. It checks
actual candidate fingerprints, PI invocation and metrics closure, prompt/commission
digests, accepted manifests, and compares inputs to the original Git-exported fixture.
An optional operator-exported RackAI observation set is matched one-to-one to PI UTC
windows with a one-second tolerance for second-resolution history timestamps. Missing,
ambiguous, reused or extra invocations fail qualification. Service, actual model,
terminal status, tool count and token counts are taken from the external evidence,
not configured values. Missing token/phase measurements remain null. The raw evidence
SHA256 is verified; the exporter and source authenticity still require operator review.
The reporter cannot prove a raw log was collected from the real server merely by hashing
it. The normalized export contract deliberately avoids changes to the existing RackAI
runtime, and its mapping to the deployed history/log format must be verified on Sidecar.
No report can mark the full V2 release qualified; a separate benchmark remains required.

The smoke entrypoint and report share one fixture pin/export implementation. Regression
coverage exercises three actual offline stub campaigns and tests the reporting path
with separate explicitly synthetic observation fixtures and deterministic clocks.
Adversarial cases cover missing telemetry, model mismatch, tool count, missing usage,
duplicate, missing, ambiguous or extra observations, mismatched raw digest, incomplete
scope, reused run, candidate/commission changes, missing quality record and wrong
revision. See docs/V2_LIVE_QUALIFICATION.md for operator collection and execution
instructions. These tests are not live evidence.

## Twenty-sixth implementation slice: shared disposable verification view contract

Sidecar preflight for 8d2b981 passed 685 tests and all host gates, but its approved
verification wrapper rejects the four V2 journal-local candidate path shapes. No
live inference occurred. One typed VerificationViewPort now covers integrated
quality, structured pytest, static compliance and provisional import normalization.
The shared implementation retains journal-local temporary directories by default,
or allocates fresh jobs/<unique-job>/verification-view directories under an explicit
canonical external verification_jobs_root. It checks the original manifest before
copying, the exact copy, and canonical candidate integrity on exit; each caller
retains its own result and mutation checks. There is no fallback to another path
after wrapper rejection. The approved Sidecar wrapper itself is unchanged.

Regression tests cover exact fresh copies and writable disposable output in both layouts,
exception cleanup, invalid root authority, canonical mutation, and a full original-fixture
subprocess-stub campaign through a strict path-checking verification wrapper across all
four view purposes. The wrapper stub exercises real local Ruff/mypy/pytest/Gitleaks but
does not emulate the Sidecar sandbox. The existing actual wrapper must pass a separate
offline preflight before model calls. No infrastructure or RackAI change.

The test-only v2_isolation_probe entrypoint runs the same original pinned fixture
with deterministic in-process reasoning and the operator's verification prefix.
No PI transport is composed and no Shared Bridge confirmation is needed. It
requires all four verification record types, real red/green outcomes and successful
offline delivery. Its evidence is explicitly separate from live qualification.

Slice 26 correction: the intermediate CI exposed an overstrict disjointness
condition. Controller-owned refactoring and normalization previews already use
pinned source copies inside journal/v2-refactor-*/candidate and
journal/v2-normalize-*/candidate. Permit only these existing staging shapes,
while continuing to prohibit the journal itself, arbitrary journal descendants,
ancestor candidates, noncanonical paths and overlapping external jobs roots.
The disposable execution view remains separate from the preview and the
preview fingerprint must remain unchanged. Six additional cases exercise both
layouts and reject untrusted evidence paths. No existing test or quality gate
is weakened.

## V2 response and campaign resource policy

V2 does not impose a universal behaviour, scenario, requirement-reference or target count.
Wire replies are bounded by the configured UTF-8 byte budget, source/test artifacts by
file byte and engineering limits, and live campaigns by configured invocation and
recovery budgets. Semantic validation and independent review remain mandatory; no
truncation, artificial requirement merging, scope expansion or bypass is permitted.
Subdivision retains an explicit, independently configurable maximum child count as a
recovery policy, not a feature size limit. Prompt byte and subdivision constraints
come from the same engineering limits used by the runtime. Legacy behaviour_steps
remains unchanged for the legacy delivery path.

## V2 bounded wire correction

A successful transport returning a response that fails typed decoding is not a
functional implementation failure or an independent semantic veto. The gateway
records the raw reply and deterministic rejection, then reissues the same
commission with a diagnostic under the configured report_corrections budget.
Original evidence, role, behaviour and prior controller feedback are preserved.
Each physical PI call still consumes the shared invocation budget. Exhaustion,
transport errors, candidate mutation, semantic vetoes and downstream authority
violations remain fail-closed; no malformed response is accepted or truncated.

## V2 exact representation normalization and specification correction

An explicitly configured import root permits the design compiler to resolve a full
Python import identity to exactly one registered implementation, without suffix or
fuzzy matching. All existing manifest and package checks still apply. The test
compiler can discard leading, absolute, unaliased `from` imports only when every
imported name and module exactly matches a selected controller symbol. No other
imports, loaders, helpers or changes to assertions are permitted. Specificator
requirement grounding failures now have their own bounded correction loop using
report_corrections; wire corrections remain separately bounded per commission and
all physical live calls share the PI invocation budget. The immutable request and
independent specification review remain binding. Downstream design/test errors
outside these narrow normalizations are still fail-closed.

## V2 requirement ownership and evidence closure

The Specificator wire contract now separates functional behaviours from typed
architecture, verification and preservation obligations. Every functional behaviour
and obligation must quote exact original source clauses under an existing requirement
span ID. The builder resolves whitespace-wrapped quotes to original text, assigns
stable obligation IDs, rejects missing/foreign/ambiguous excerpts and functional
quotes overlapping controller obligations. Independent specification review assesses
semantic completeness and ownership of mixed spans; the deterministic builder does
not claim to infer the meaning of arbitrary prose. Tester facts expose only the
package's functional behaviours and public callable methods, not the raw campaign
specification or controller obligations. Existing constructor fields and logic mode
remain supported; direct private-method call scenarios remain prohibited.

Final acceptance binds all obligation IDs to explicit candidate-specific evidence:
original and final registry plus architecture audit, structured per-behaviour test
verification and integrated quality records, or original and final file manifests
and actual changed artifacts. The independent campaign Reviewer must assess each
obligation, cite its permitted primary evidence and provide a reason. Missing,
foreign, duplicate or unsupported decisions and negative verdicts prevent acceptance.
This is evidence-backed semantic closure, not a claim that arbitrary architectural
or preservation prose can be proved by a generic automatic verifier. Existing
manifest, authority, quality, rollback and independent review gates remain binding.

## V2 per-behaviour test submission correction

The compiler distinguishes recoverable model scenario rejection from authority,
manifest, framework and artifact-write failures. A rejected scenario yields a
typed diagnostic before any candidate write. The package controller recommissions
only the active behaviour using the configured report_corrections budget, preserving
its facts, original diagnostic and all earlier accepted provisional groups. Every
physical call consumes the existing PI invocation budget. Candidate mutation,
foreign typed decisions, compiler invariant failures, normalization failure and
exhaustion remain fail-closed. No controller-owned guards or private calls are
accepted from the model. The acceptance reporter independently rechecks exact
obligation ID coverage and candidate-linked reviewer evidence.

## V2 controller-assigned selectable requirement clauses

The Specificator now returns only identifiers from a controller-generated immutable
catalog, never copied excerpts. Paragraph identities are retained as a prefix and
punctuation/whitespace boundaries define addressable clauses with original offsets
and exact text; dotted names, decimals and inline quoted code are preserved by the
conservative segmentation rule. The controller checks every clause is accounted for,
rejects foreign, repeated and conflicting ownership references, and constructs
functional excerpts and obligation grounds directly from the catalog. Missing and
conflicting IDs are identified in diagnostics. Multiple independent functional
behaviours may share a clause. The independent specification Reviewer still judges
semantic completeness, minimality and ownership against the original text; the
mechanical segmentation is not a semantic parser, and genuinely mixed clauses may
require a future finer-grained ownership design. The existing evidence-closure,
Tester correction, rollback and invocation-budget controls remain unchanged.
