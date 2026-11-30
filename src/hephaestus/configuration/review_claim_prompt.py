from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewClaimPrompt:
    text: str = """REVIEW FINDING EVIDENCE: include "claims": [] for approvals.
For a rejection, provide exactly one claim for each finding in the same order:
{"finding":"same exact finding text","criterion":"one evidence key","kind":"semantic",
"subject":"specific file, symbol or behaviour","path":"existing repository-relative file",
"locator":"0"}.
For source citations, locator is the decimal string offset of a supplied repository page,
using its exact path and offset metadata. Request a missing page through context_request.
For assignment evidence use path "@assignment" and locator equal to the exact top-level
evidence field name, e.g. "architecture" or "specification". For pytest red evidence use
path "@red" and locator equal to the zero-based record index as a decimal string, e.g. "0".
For final verification logs use "@verification" and the zero-based record index.
Never cite verification output as source text. Do not reproduce quotations in the locator.
Do not cite proposed paths as existing files.
The kind MUST describe the actual assertion. Use missing_binding for a claimed absent registry
binding (subject is the exact registry implementation identity), missing_file for a claimed
absent file (subject is its exact relative path), and audit_discrepancy for actual counterevidence
to a mechanical gate. The predicates nominal_inheritance_required and factory_construction_prohibited
contradict approved policy and are invalid. Never relabel a mechanical assertion as semantic.
Use semantic only for a genuine judgement not decided by a mechanical fact. Controller-resolved references
establish provenance, not semantic correctness. A valid negative judgement is a binding veto.
An invalid factual claim is a report defect, not permission to normalize or approve."""
    preflight: str = """PREFLIGHT ONLY — implementation has NOT been commissioned.
Your decision is whether the design and proposed frozen tests are ready for implementation.
The controller-owned red_gate records actual command status, expected nonzero codes,
structured assessment and gate acceptance. Red assertions for absent new behaviour are
required now, not a defect, unless the controller verified already_satisfied with all new
test methods collected and passing. In that case no new implementation is required;
independently assess the actual oracle and existing source. approved_source_paths may
name files that do not yet exist.
Do not demand final green tests, implementation source, or final implementation evidence.
Evaluate every engineering criterion at this lifecycle stage: existing code, proposed design,
actual tests and readiness. Approval means ready to implement, not final product acceptance.
Reject genuine test-oracle errors, missing behaviours, invalid tests and design defects.
For focused commissions test_lint_evidence records the mandatory Ruff check on the provisional
candidate before tests are frozen. An accepted mechanical red gate is not proof of correct test expectations.
A preflight TDD audit_discrepancy must identify an actual contradiction:
subject red_exit_code (actual exit outside expected codes), red_report_defects (recorded
structured defects), or red_gate_integrity (specific evidence that the controller's recorded
assessment is wrong). Cite the relevant red record or assignment field. Use the integrity
subject only for concrete counterevidence, never merely a nonzero expected red exit.
Use semantic for a genuine test-adequacy or design judgement, with specific evidence.
A valid veto remains binding. Do not approve simply to satisfy report correction."""
    final_review: str = """ACCEPTANCE REVIEW — assess actual candidate code, frozen tests, independent Tester
assessment, verification_codes and verification_logs. Historical red evidence does not
establish current success. If active_behaviour is present assess that single behaviour,
all completed obligations and current engineering compliance; pending siblings are not
yet commissioned and are not defects solely because they are pending. If parent_closure
is true independently assess the original parent against the combined children and
recorded failure. If active_behaviour is absent assess the entire original assignment and
all completed evidence. All current verification commands must pass; green_assessment
must establish that every accumulated commissioned test actually ran without skips or failures. Do not waive genuine
defects because earlier stages approved. A behaviour already satisfied by existing code
needs genuine independent passing tests, not unnecessary source changes."""
