# Hephaestus engineering rules

- Five distinct roles: Specificator, Architect, Tester, Developer, Reviewer. External project manager owns scheduling.
- Python 3.14, typed OOP, composition, SOLID, explicit Protocol interfaces at behavioural boundaries.
- No weakening approved tests or standards. Keep each class at most 100 physical lines.
- At most two substantive parameters per function or method; no variadics. Use typed request objects.
- At most three branches per if/elif/else chain or match. No standalone functions anywhere; all functions are class methods.
- No module-level variables; defaults live in frozen configuration dataclasses supplied through composition.
- No dictionaries/Mapping as method inputs or outputs; typed records/scalars/typed collections only.
- Dictionaries may exist inside methods/classes, including JSON parsing at adapter boundaries. Follow ENG-001–016
  as mapped in docs/ENGINEERING_STANDARDS.md; project-specific technology and persistence rules apply.
- No access to hosted inference: all local inference must route through RackAI Shared Bridge.
- Never grant an implementing agent the authority to change acceptance policy.
- Maintain separation of policy, execution adapters, workflow and target workspace.
- No automated merge, push or deployment without separate operator approval.
- Test deterministic controls and failure cases before integrating live PI.

- Concrete services may only be assembled in composition.py. Inject ports into consumers.
- Every production behavioural class needs a real Protocol and a consuming boundary; explicit
  value-type and framework exceptions must be documented in the self-compliance registry.
- Run the architecture checker, strict mypy, Ruff, full tests with at least 90% branch coverage
  and secret scanning before accepting changes. Do not waive failed checks.
- No agent may unilaterally change the architecture registry or acceptance pipeline.

- ENG-017–021: classify source by responsibility, one class per snake_case module, only factories
  construct/import concrete services, no catch-all packages, tests mirror source classifications.

- Mandatory whole-repository compliance at intake and before acceptance; legacy code must be
  normalized before feature work. Never grandfather old source or tests. Only the controlled
  normalization phase may relocate/refactor existing tests while preserving behavior and coverage.

- Mandatory normalization requires explicit requesting-agent approval (preapproval permitted).
  If approval is absent, return approval_required before migration or feature development.

- Self and target use the same whole-repository architecture registry and mandatory quality plan.
  The architect proposes a complete architecture_manifest when registration changes; only the
  controller applies it. Ruff, strict mypy, 90% branch coverage and Gitleaks cannot be waived.

- Prefer small ordered behavioural steps for complex work. Recovery must preserve original scope,
  acceptance criteria, frozen tests and mandatory quality checks. Diagnose, then route responsibility;
  never repeatedly retry without an explicit bound. No partial candidate is an accepted delivery.

- ENG-022: search for existing equivalent behaviour before implementation; consolidate true duplication
  through typed interfaces. Independent reviewer must give concrete reuse/duplication evidence.

- Specificator owns behavioural specification, not technical design or business authority. Freeze
  its grounded behaviour IDs before feature design; every subsequent role must account for them.
  The original requester task remains binding; material ambiguity or omission escalates to requester.
  The controller checks trace completeness, not semantic truth. No role may replace another role.
