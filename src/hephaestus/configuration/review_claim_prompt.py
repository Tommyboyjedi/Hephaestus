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
