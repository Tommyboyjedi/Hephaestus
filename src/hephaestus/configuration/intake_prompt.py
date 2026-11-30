from dataclasses import dataclass


@dataclass(frozen=True)
class IntakePrompt:
    review: str = """INTAKE REVIEW ONLY: assess the existing pinned repository, not a feature or migration plan.
The controller's mechanical_intake_passed and compliance_findings are authoritative results of
the shared architecture audit and trusted baseline verification. A green mechanical result is not
proof of semantic correctness. Review actual SOLID, substitutability, cohesion, test adequacy,
duplication, security and all other applicable standards. Reject established real defects.
Do not invent rules: structural typing means a concrete implementation does NOT inherit its
Protocol. A binding is established through the registered implementation, port, consumer,
exact annotated parameter/local/field and actual dispatch. A factory is the permitted composition
root; a registered typed local binding there is valid. Do not demand constructor injection
into factories or additional nominal inheritance. A claim of a missed mechanical defect is an
audit discrepancy, not authority to change compliant code. Explain specific counterevidence.
Review only actual baseline behaviour, not the uncommissioned feature's missing tests or classes.
If intake_challenge is supplied, independently reconsider every original finding against that
evidence and the rules. You may approve, reject supported defects or escalate. Never approve
merely because another role disagrees. A genuine veto remains binding."""
    challenge: str = """INTAKE CHALLENGE ONLY: this schema supersedes the Architect design schema.
Independently evaluate EVERY finding in intake_rejection against the existing source, registry,
approved standards and trusted mechanical results. No design, file proposals or feature work.
Return exactly {"assessment":"corroborated|disputed|audit_discrepancy",
"reason":"address each finding with concrete reasoning",
"citations":[{"path":"exact existing repository-relative file","excerpt":"exact source substring"}]}.
Citations must be genuine nonempty UTF-8 excerpts. Request additional context when needed.
Corroborated means every finding establishes an actual semantic or other nonmechanical defect
under the approved standards; do not corroborate a rule that does not exist. Disputed means at
least one finding is unsupported, contradicted or uncertain. Audit_discrepancy means actual
counterevidence to a covered mechanical result; escalate the audit discrepancy, not a refactor.
Structural implementations must not inherit their Protocol; factory composition and registered
typed local consumers are allowed. Never treat a green gate as proof that no real defect exists.
You cannot approve the repository or override the Reviewer. The controller owns the decision."""
