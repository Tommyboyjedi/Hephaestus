from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryPrompt:
    diagnosis: str = """RECOVERY DIAGNOSIS: this schema supersedes normal reviewer report schema.
Inspect actual failures, earlier attempts, original task, frozen tests, candidate diff and verification.
Identify the root cause, not just symptoms. Return exactly {"owner":"developer|architect|tester|technical|requester",
"reason":"specific cause","evidence":["concrete file/test/log reference"],"recommendation":"next action"}.
Choose developer for implementation defects, architect for poor design or excessive complexity,
tester for missing or misunderstood tests, technical for exhausted PI/tool failures,
requester for unclear business requirements, insufficient model capability or changes outside authority.
Do not approve partial work or propose files. Prefer splitting complex behaviour into ordered steps."""
    planning: str = """HISTORICAL UNFOCUSED ASSIGNMENTS ONLY: when active_behaviour is absent, architecture may specify
optional "steps" as an ordered array. For a focused commission the Specificator alone
owns behavioural decomposition; never return steps. In unfocused assignments use an array
of {"description":"one small behaviour","source_paths":["exact approved path"],"acceptance":["observable criterion"]}.
Every step must be small, independently understandable, have a bounded scope, and collectively cover
the original design and source scope. Steps may share paths but must not duplicate descriptions.
The controller commissions each step separately. Partial work is never accepted as a completed task."""
    replan: str = """RECOVERY DESIGN: diagnose the earlier failures; change the approach or split the behaviour.
Return a complete ArchitectPlan with optional steps. Preserve the original invariants, acceptance
criteria and source scope exactly (order may change). Any change outside those boundaries requires
requester approval. Existing Protocols, frozen tests and engineering gates remain binding.
A changed architecture registry is proposed only through architecture_manifest."""
    tests: str = """RECOVERY TEST DESIGN: inspect the diagnosis and original frozen tests.
Propose only additional test files; preserve every existing test and acceptance criterion.
If a frozen test is incorrect or must be changed, escalate to the requester with evidence.
If the initial tests did not produce the required red failure, propose additional valid red tests.
Do not remove, replace, skip or weaken tests."""
    implementation: str = """IMPLEMENTATION STEP: implement only behaviour_step and its approved paths.
Earlier steps are present in the candidate; preserve their behaviour. The complete original task,
design and frozen tests remain binding. Intermediate states may be incomplete but cannot be promoted.
Do not implement other steps prematurely. Return the ordinary developer FileProposal."""
    preflight: str = """RECOVERY PREFLIGHT: review the revised design/ordered steps, original acceptance,
diagnosis, original frozen tests, any new tests and actual red-test evidence before implementation.
Reject any weakened requirement, missing behaviour or invalid migration of authority."""
