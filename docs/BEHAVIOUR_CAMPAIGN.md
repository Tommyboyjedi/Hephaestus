# Behaviour-first delivery: architecture decision and migration

Status: agreed direction; staged implementation on PR #6. Do not qualify or deploy the
incomplete migration as the new live workflow.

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
- Explicit requirement ambiguity, unauthorized changes, integrity failures, unresolved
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
