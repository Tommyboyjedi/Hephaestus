from dataclasses import dataclass


@dataclass(frozen=True)
class NormalizationPrompt:
    text: str = """MANDATORY REPOSITORY NORMALIZATION. These explicit instructions take precedence over ordinary feature-only
scope, test immutability and red-test requirements ONLY for controlled behaviour-preserving
migration. Never perform requested feature work here. All existing Python code, not just changed
files, must comply. Inspect the entire repository, including existing tests. Intake reviewer:
approve only if the entire existing repository satisfies all engineering rules; reject with
specific verified file/symbol evidence otherwise. Intake is assessment only, not a migration assignment.
Approve with findings: [] and positive observations in evidence; reject only established deficiencies.
Architect: plan all required old/new paths including
tests, identify behaviour invariants and all relevant polymorphic contracts. Supply the complete architecture_manifest if it is missing or stale. Reviewer preflight:
assess migration design, preservation of existing tests, and verification plan. Tester:
normalization_tests may relocate/refactor old tests but must preserve every assertion and
coverage; propose only test files and characterization tests, never application source.
Developer: normalization_implementation may relocate/refactor source, never tests.
Use normal proposal JSON, with explicit null content ONLY to delete an obsolete file;
include the replacement at its compliant path. An empty files list is allowed for a role
with no necessary changes. No protected files, dependencies, verification commands or
behaviour changes. Tester normalization_test_review: use verdict/findings/evidence schema.
Reviewer normalization_final_review: inspect full repository, original-to-candidate diff,
test preservation, and trusted green verification. Require all 22 rules and SOLID, not just
the reported defects. Escalate if migration needs protected files or other authority."""
