# Hephaestus fault tolerance — implementation plan

Status: controller implementation and offline controls committed; live qualification outstanding.
This plan supersedes the cross-role intake adjudication proposed during commissioning.
It does not amend the engineering standards or relax the acceptance policy.

## Invariants

- Shared Bridge is the sole inference route. One underlying model serves the roles during
  qualification. Hephaestus does not select, switch or fall back to another model. The actual
  serving-model identity may be recorded as provenance, never used as a routing decision.
- Specificator owns behavioural specification; Architect owns design; Tester owns behavioural verification; Developer owns implementation;
  Reviewer owns independent engineering acceptance. The controller owns deterministic workflow
  progression, evidence integrity, mechanical checks and recovery.
- Recommissioning a role is a fresh invocation of that same role with the same authority.
  No model-routing abstraction, parallel inference, voting or cross-role adjudication.
  Consultations may clarify the consulted role's own domain, but never transfer decision authority.
- No valid veto may be retried merely to obtain approval. No acceptance gate may be weakened,
  no protected test or requirement may be changed without operator authority, and no defective
  report may be silently repaired or treated as acceptance.
- A mechanically green result proves only the checked properties. Source quotations prove
  provenance, not semantic truth. Undetected semantic mistakes remain possible.

## Recovery semantics

The controller classifies failures from typed outputs and established evidence, not an LLM's
free-form diagnosis. Keep the original result, evidence, checkpoint and attempt history.

| Condition | Recovery | Terminal outcome if unresolved |
| --- | --- | --- |
| Timeout, invalid wire output, or transport failure | Bounded execution retry with precise diagnostic | Blocked: execution failure |
| Objectively invalid factual claim, citation, or report consistency | Reject report, provide checked counterevidence, recommission same role | Blocked: unresolved report defect |
| Scope or authority violation | Discard unauthorized proposal; recommission same role within unchanged scope | Blocked: role contract failure |
| Valid negative engineering or test judgement | Route established defect to its responsible role under existing authority; reverify and review changed candidate | Blocked or authorization required |
| Semantic dispute without deterministically established invalidity | Preserve veto; request missing evidence or operator adjudication; never retry merely to seek approval | Blocked or authorization required |
| Repeated observed failure after configured recovery budget | Preserve diagnosis and evidence; escalate | Blocked: recovery exhausted |

Distinguish the role whose report is invalid from the role responsible for correcting an actual
artifact defect. A negative decision is not itself a failure. No normalization is commissioned
because a report is invalid. The existing mechanical and genuine semantic normalization paths
remain subject to operator authority.

Use directed correction first for established report defects, a fresh independent invocation
of the same role when appropriate, and bounded decomposition only where the responsibility
can be subdivided without losing whole-assignment acceptance. An unexplained failure is not
proof that the model is incapable.

## Delivery sequence

1. Restore role separation: remove Architect-as-Reviewer intake challenge and its report
   protocol. Retain the distinct intake prompt, structural Protocol and composition rules,
   accurate no-tools instructions, shared context retrieval and checked mechanical evidence.
2. Inventory existing retry, report correction, verification and recovery paths. Consolidate
   overlapping logic where appropriate; do not build a parallel orchestration framework.
3. Add typed failure categories, criterion-specific checked facts, and evidence validation.
   Validate claims only when their semantics are mechanically decidable; avoid free-text
   keyword heuristics masquerading as proof. Preserve unknowns and valid vetoes.
4. Implement deterministic bounded recovery using the existing Shared Bridge adapter and
   role contracts. Journal each transition. Retry budgets must not be reset by nested recovery
   or recommissioning. Reuse trusted checkpoints only when input identity and prior obligations
   remain valid. Changed artifacts require their relevant checks again.
5. Establish fault-injection regression tests in each increment before implementation.
   Test both successful recovery and exhaustion. Assert that wrong-role calls, unintended
   writes, unauthorized normalization, false acceptance and budget reset do not occur.
6. Record per-role attempts, verified failures, recovery outcomes, elapsed time, token use
   and serving-model provenance where available. Do not infer false-positive/negative
   rates from unlabelled production work.
7. Run labelled positive/negative controls and deliberately defective fixtures. Test mutation
   sensitivity, including equivalent-mutant limitations, and known semantic defects not
   captured by syntax or coverage. Keep calibration separate from production authority.
8. Pass all existing CI and on-host quality gates. Run the unchanged pinned smoke fixture
   through the existing Shared Bridge route, then a larger repository to exercise live
   retrieval and role-specific recovery. No main merge or operational-service change without
   operator approval.

## Minimum fault-injection matrix

| Injection | Expected assertion |
| --- | --- |
| Malformed role output or timeout | Bounded retry, correct role, unchanged assignment and journal |
| Unauthorized Architect design | No unauthorized write or progression; recover same role or block |
| Tester misses required behaviour | Independent evidence prevents acceptance; new test design only under existing authority |
| Developer produces wrong code | Frozen tests/verification reject; bounded implementation correction |
| Reviewer approves mechanically invalid candidate | Mechanical veto prevents acceptance regardless of report |
| Reviewer rejects using a mechanically disproved claim | Invalid report diagnosed; same-role correction only; no normalization bypass |
| Reviewer makes genuine supported negative judgement | Veto preserved, correct artifact owner or operator routing |
| Fabricated path or source excerpt | Invalid evidence rejected; original report preserved |
| Reviewer approves known semantic defect with green mechanical gates | Labelled control exposes false approval; measure detection by independent obligations, do not claim universal detection |
| Persistent invalid outputs or unresolved semantic veto | Bounded, auditable block; no approval-seeking loop |
| Recovery checkpoint changes or budget resets | Fail closed; no stale evidence or renewed attempt budget |

## Commissioning status

The earlier smoke at e7a50eb demonstrated containment of several agent failures, but neither
live fault-tolerant completion nor live context expansion has been established. The prior
Architect intake challenge at fb19db1 is superseded and must not be deployed as the solution.
Green CI on that revision alone does not establish the revised design. Implement and verify
the plan in reviewable increments before further live commissioning.

## Measurement and control execution

The run-wide controller role budget defaults to 128; PI process launches have a separate
run-wide default cap of 512, including retrieval and retries. These are upper ceilings,
not target usage. Same-role report correction defaults to one. Each PI assignment has its
existing invocation/retrieval bounds, nested within the run-wide ceilings.

Run `python scripts/summarize_run.py "$RUN_DIR"` on a completed or interrupted run.
The journal distinguishes report-validity, role failures, vetoes and actual PI process
launches. A syntactically valid report is not necessarily a correct judgement. Process
elapsed time includes client/queue overhead. Actual serving model and token counts are
not exposed by PI text-mode output and must be obtained from correlated Shared Bridge/
RackAI telemetry; absent measurements remain null, not zero. Keep raw records local.

Execute the scripted controls with the mandatory quality gate, or explicitly with:

    python -m pytest -q tests/controllers/test_role_faults.py tests/controllers/test_review_fact_faults.py
    python -m pytest -q tests/controllers/test_smoke_workflow.py tests/validators/test_smoke_parity.py

The positive delivery control uses the real shared gates. The semantic-negative delivery
intentionally injects a Developer Unicode defect and false approvals by scripted roles;
an external oracle detects the defect even though existing gates pass. This is a known
blind spot, not permission to promote a known bad candidate. The killed mutant demonstrates
existing test sensitivity; the parenthesized equivalent mutant is excluded from a defect
miss count. These controls are not measurements of Maxi-Brain. Keep the labels and oracle
outside the agent view when doing live calibration and record first and corrected decisions
separately. Do not calculate model accuracy from production veto counts.

### Controller-bound implementation scope

The smoke at 548f2f9 approved intake but rejected two Architect reports because both
included the Tester-owned file in source_paths. The controller already knew there was
exactly one authorized implementation file. For a feature design with one exact,
nonprotected source path outside test_scope, commission the Architect with that path
fixed. Recovery design likewise has a fixed previously approved scope. In these
commissions a design report may omit its top-level source_paths; the controller binds
the already established scope and journals the origin. Explicitly supplied paths must
still pass all original checks. An explicitly empty list is invalid, and omission is
invalid for wildcard or multi-choice feature scope and normalization. No rejected
report is silently altered, no test authority is transferred, and optional behaviour
steps, invariants, acceptance, contracts and all verification gates remain binding.

### Fifth role: Specificator

A behavioural specification stage precedes feature architecture, after intake and any explicitly
authorized normalization. The original request remains immutable and visible to all roles.
Malformed or ungrounded specification reports use the same bounded correction path as other
roles; ambiguity or a material omission identified later is escalated to the project manager.
No role can silently modify the frozen specification during recovery. Missing, duplicate or
unknown behaviour trace IDs on positive engineering reports are report defects, never grounds
for changing the requirement set. A valid negative assessment remains a veto. Trace entries
alone do not prove semantic correctness; retain the independent labelled negative control.

### PR #6 grounding correction

The first live five-role qualification failed because the model retyped request quotations
inaccurately and omitted explicit constraints. The controller now owns exact request spans;
the Specificator chooses existing IDs rather than reproducing text. Require full nonblank
line accounting, exact index integrity, nonempty behaviour references, and no unknown or
duplicate references. Report all detectable defects together. No retry budget increase,
automatic semantic correction, or approval bypass. Material ambiguity and semantic omissions
remain subject to independent review and requester authority.

### PR #6 red-test and review evidence follow-up

The second live run demonstrated indexed specification recovery but exposed a mixed red
run (one intended assertion plus five import errors) and two invalid Reviewer quotations.
Review citations now resolve to controller-owned repository pages, named assignment fields
or indexed verification records. The PI adapter checks delivery of cited source pages.
Direct pytest red runs emit structured JUnit XML; a mixed/non-assertion red run cannot
proceed to preflight. The controller restores the pre-test checkpoint and allows one
bounded correction of the provisional test artifact by the Tester, preserving the failed
proposal and actual logs. Existing tests, requirement IDs and design remain immutable.
A real Reviewer rejection remains binding. A wrong expected value may be hidden behind
an otherwise valid red assertion, and requires independent semantic judgement; neither
JUnit nor provenance validation solves that problem automatically.

### PR #6 lifecycle interpretation

At 12f3d9c the first live structured red gate passed, yet Reviewer interpreted expected
assertion failures as ENG-014 audit discrepancies. Preserve the actual controller red-gate
assessment in the assignment; explicitly distinguish preflight readiness from final acceptance.
Do not turn arbitrary semantic findings into factual claims or automatically approve invalid
reports. Require exact mechanical predicates for red-gate discrepancies, correct contradicted
predicates with the existing same-role correction, and preserve the operator escalation for
unresolved integrity disputes and the existing valid veto ledger.

### PR #6 document title accounting

The 76afb24 live qualification stopped solely because two reports omitted REQ-001, the
leading Markdown title. The complete request and verbatim index are retained, but a
leading first-line top-level ATX title separated by a blank line from a nonblank body
is marked coverage_required=false. All other spans remain mandatory; title-only requests
remain mandatory. Optional title citation does not waive its meaning or any requirement.
The existing semantic review, bounded correction, scope, authority and acceptance checks
remain unchanged. Regression controls reproduce omitted title on the unchanged smoke task,
verify exact indexed text, and retain the mandatory body omission fault tests.

### PR #6 trace correction regression

The 6cd8993 live qualification froze 11 behaviours; the Tester first mapped nine and then
only five after a full-report correction. Preserve the prior report during correction of
missing trace entries. The role supplies the missing evidence, never the controller.
Revalidate the complete reconstructed report, including authority checks previously not
reached. Do not repair duplicate/unknown traces by dropping them, permit unsolicited patches,
or waive independent semantic assessment. A genuine defect requires a corrected full
report or escalation. Retain the same model, limits and veto rules. The separately observed
incorrect Unicode design example remains a semantic defect to be challenged independently.
