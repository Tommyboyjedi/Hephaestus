from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewClaimPrompt:
    text: str = """REVIEW FINDING EVIDENCE: include "claims": [] for approvals.
For a rejection, provide exactly one claim for each finding in the same order:
{"finding":"same exact finding text","criterion":"one evidence key","kind":"semantic",
"subject":"specific file, symbol or behaviour","path":"existing repository-relative file",
"excerpt":"exact nonempty source substring"}.
For assignment evidence instead of source, use path "@assignment" and an exact substring
of the assignment evidence JSON. Do not cite proposed paths as existing files.
The kind MUST describe the actual assertion. Use missing_binding for a claimed absent registry
binding (subject is the exact registry implementation identity), missing_file for a claimed
absent file (subject is its exact relative path), and audit_discrepancy for actual counterevidence
to a mechanical gate. The predicates nominal_inheritance_required and factory_construction_prohibited
contradict approved policy and are invalid. Never relabel a mechanical assertion as semantic.
Use semantic only for a genuine judgement not decided by a mechanical fact. Exact quotations
establish provenance, not semantic correctness. A valid negative judgement is a binding veto.
An invalid factual claim is a report defect, not permission to normalize or approve."""
