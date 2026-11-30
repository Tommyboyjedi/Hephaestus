# Hephaestus engineering standards

Mandatory for production source: SOLID, composition over inheritance, typed structural Protocol
interfaces with actual consumers, explicit injection, central composition, 100 physical lines
per class and at most two substantive parameters per method. Value/request objects, enums and
controlled exceptions are explicitly listed with reasons in architecture.json. All authored functions belong to classes, including CLI and AST tooling. No implicit exception for new classes.

Acceptance requires Ruff, strict mypy, architecture audit, all tests, 90% branch-inclusive
coverage and secret scanning. The architecture audit checks registered classes, stale exceptions,
class/method limits, Protocol method presence, consuming annotations/calls and direct concrete
dependencies outside composition. It is an AST-based detector, not a proof of SOLID or all
possible dynamic dependencies. The reviewer must assess semantic substitutability, cohesion,
interface segregation and whether the abstraction is genuinely appropriate.

Changes to the registry, standards, protected tests and verification are operator-controlled.
The first implementation of the audit and its exception register is a proposed baseline until
independently verified. A failed gate must be corrected rather than weakened.

Target-project checks protect existing Protocol definitions and enforce class-size, typed methods,
method arity and explicit contracts on all applicable classes. The consumer must actually dispatch through
an injected interface outside composition; the composition factory may construct implementations and dispatch through a registered typed local binding. Structural Protocol implementations do not inherit their Protocol. Exceptions are
operator-owned. This is intentionally a conservative Python subset; framework-specific patterns
require explicit approval rather than silent bypasses.

Concrete implementation inheritance and duplicate contract registrations are rejected by the
target structural checker. The self-audit also rejects mutable dataclass exceptions and entries
that overlap an interface and an exception. These are structural checks, not semantic proofs.

All concrete behavioural classes, including legacy components, must have a real contract or explicit
operator-approved exception. The self-audit checks the exact registered parameter, local or
field annotation at the consuming boundary; a reference elsewhere in the module is insufficient.


## Shared engineering rules (ENG-001–016)

Source: HappieChappie approved engineering standards, docs/ENGINEERING_STANDARDS.md,
stage12-reliability, approved 2026-11-24. The following mapping preserves their intent
without imposing HappieChappie's web/database stack on this independent CLI.

| Rule | Hephaestus enforcement |
| --- | --- |
| ENG-001 OOP | Role decisions in injected classes; no standalone functions |
| ENG-002 Size | Maximum 100 physical lines from class declaration, excluding decorators |
| ENG-003 Inheritance | Registered concrete implementations use composition; explicit value/framework exceptions |
| ENG-004 Parameters | All application functions and methods: max two, no variadics, including optional and keyword-only |
| ENG-005 Types | Strict mypy; signature annotations and explicit Any rejection; structured requests |
| ENG-006 Branches | Max three conditional arms (if chains and match) |
| ENG-007 SRP | Independent review; narrow ports |
| ENG-008 Constants | Named limits, configuration; reviewer checks unexplained literals |
| ENG-009 SQL-first | Applicable to relational target projects, not this CLI |
| ENG-010 Persistence | No operational database in CLI; run evidence is an external artifact, scheduler owns durable state |
| ENG-011 Boundaries | Explicit ports and composition root; dependency changes protected |
| ENG-012 Stack | Python 3.14 CLI, PI and RackAI; target project stack remains operator-controlled |
| ENG-013 Security | Fail closed, preserve evidence, secret scanning; OS isolation must be validated |
| ENG-014 TDD | Baseline green/new tests red, protected tests, independent acceptance, regression checks |
| ENG-015 Git delivery | Pinned Git baseline, independent candidate, CI and operator promotion |
| ENG-016 Maintainability | Independent review and structural gates; no duplicated business logic |

Target exceptions are exact file:symbol identifiers from operator policy, never agent-created;
they do not waive signature, branch or class-size checks. Test fixtures and tool entry points
are separate from application source; semantic SOLID, test adequacy, technology and persistence
review remain mandatory. No claim is made that Python AST alone validates TypeScript or SQL.

The Reviewer must supply evidence for each ENG-001–022 rule (with justified non-applicability)
and an affirmative engineering_compliant verdict, independently of SOLID and test adequacy.
A green suite cannot override a negative or missing engineering verdict.


## Mandatory object-only amendment (v0.6)

The operator explicitly supersedes the earlier standalone-function exceptions. Every authored
Python function is a method of a class, including CLI entry points, helpers and test methods.
Module-level data/configuration assignments are prohibited: use frozen configuration dataclasses
with defaults, and pass configuration to services through composition. Imports, type declarations
and the conventional module entry-point guard are not runtime configuration variables.

Application method and Protocol inputs/outputs must be typed records, classes, scalar values
or typed collections of those values, never dictionaries or Mapping interfaces. Internal
dictionaries (including class variables) and JSON/TOML parsing local to adapters are permitted.
JSON is a wire format only: decode to explicit typed messages at the boundary, serialize at
the reporting boundary. Do not hide a dictionary inside an opaque domain wrapper.

The shared SyntaxInspector rejects standalone functions, module assignments, dictionary/Mapping/
Any annotations and literal dictionary returns, as well as previous limits. These structural
checks do not prove every dynamically constructed value's type; strict typing and reviewer
inspection remain mandatory. No agent may introduce exceptions to these three rules.

Self-audit also checks test and tooling classes for the object-only prohibitions and class-size limit.
Pytest fixture and parametrization signatures are treated consistently in self and target checks;
production arity limits remain mandatory. Imported type aliases, common mapping
constructors, dictionary-returning locals and dictionary fields in DTO dataclasses are checked.

## ENG-017–021: package structure

- ENG-017: Python modules reside in src/<application>/<classification>/ or <application>/<classification>/.
  Classifications: data_classes, interfaces, services, controllers, repositories, adapters, validators,
  configuration, factories, enums, exceptions, entrypoints. Protocols belong in interfaces; dataclasses
  in data_classes or configuration; enums and exceptions in their respective packages.
- ENG-018: one top-level class per snake_case module, including tests. Empty/docstring package
  initializers and single named type-alias modules in data_classes are the only nonclass modules.
- ENG-019: only factories import concrete application services; other source packages depend on
  interfaces, data_classes, configuration, enums and exceptions. No package initializer re-exports.
- ENG-020: subpackages may group related responsibilities; no misc, miscellaneous, common, helpers,
  utils or utilities packages. Cohesion of domain subdivisions requires reviewer judgement.
- ENG-021: tests mirror the source classifications under tests/<classification>/, optionally with
  corresponding responsibility subpackages. The source directory must exist or appear in the
  approved architect plan during test design, and exist in the completed candidate. Test doubles
  are permitted in test packages.

The shared package checker evaluates all Hephaestus production and test modules and the entire candidate repository on intake and before acceptance. Existing legacy code is
mandatorily normalized before feature work; no legacy standard or grandfathering. The reviewer must supply
evidence for ENG-017–021 alongside the existing rules. The checker validates imports statically,
not all dynamic imports or cross-language dependencies. Project-specific verification remains mandatory.

## Mandatory normalization (no legacy exemptions)

Every job starts with whole-repository compliance inspection and, if structurally clean, independent intake review. A failed structural scan directly triggers remediation. Any
noncompliance makes behaviour-preserving normalization mandatory, but requires a single
explicit approval from the requesting agent before any refactoring begins. A request may include
preapproval. Without it, return approval_required and the pinned revision/evidence; no migration
or feature work is permitted. Once approved, normalize before the requested feature reaches its architect. Exact migration paths must be approved by the architect;
only the tester may migrate tests and only the developer may migrate source. Deletions require
explicit null content and are forbidden in ordinary feature work. Original snapshots, trusted
verification commands, protected files and independent approvals remain authoritative. Normalization
must pass the whole-repository scan, trusted verification and tester/reviewer review before a new
normalized baseline is established. Failure blocks feature work; no partial candidate is accepted.

Feature scope does not limit mandatory normalization of tracked Python source and tests; the
requesting agent's normalization approval provides that authority. Explicit protected/immutable paths, project
requirements and trusted verification settings remain binding. If those conflict with required
normalization, the run escalates and blocks, rather than accepting a legacy exception. A fresh
attempt starts from the original baseline. The final feature reviewer reviews the whole repository.


## Shared acceptance — no separate self and target standards

Both self CI and target intake/acceptance invoke the same repository-wide ArchitectureAudit.
Every production class must appear in architecture.json as a binding, Protocol or immutable
value/enum/exception entry. Names are relative to the application package for a single package
and package-qualified for multiple packages. An empty registry cannot exempt legacy services.
The architect may propose a complete registry replacement via the typed plan's
architecture_manifest (serialized JSON text). Only the controller applies it to the disposable
candidate; the preflight reviewer sees the actual change. Developer/tester edits remain forbidden.
New method-bearing exceptions require explicit requester approval; existing registered exceptions
must remain exact and valid. Explicit immutable/authority registry paths cannot be changed.

Registry bindings name implementation, port, consumer_module, receiver, annotation_sites and
optional additional_consumers (each with module and receiver). Dependency bundles, typed local
bindings and constructor injection use the same binding checker. Full registration and checks
are mandatory at intake and on both normalized and feature candidates. Self and target check the
same test/tooling layout. Each Python example must belong to a separately registered example
project, recursively audited by the same architecture gate. Example execution checks are separate
from the main application's coverage.

The mandatory quality command plan is also shared: Ruff (Python 3.14, 100-character line length),
strict mypy, pytest with 90% branch-inclusive application-source coverage (including namespace-package directories), and Gitleaks. Requester
verify/red commands supplement these gates, never replace them. They run in disposable verification
views at intake (when structure passes), normalization acceptance and feature acceptance.
Missing tools, failed commands and missing evidence cannot yield acceptance.

Only pytest-collected test methods and fixture methods in Test classes receive the framework arity
exception. Typing, branch, class size, dictionary and standalone-function checks still apply to tests.
The identical syntax path is used for both self and target test code; scripts use application rules.

## Bounded recovery and behavioural decomposition

A feature receives a bounded developer correction budget. When exhausted (or when preflight
rejects), the independent reviewer must diagnose the failure and name the responsible role with
concrete evidence and a recommended action. The requester remains the authority for business
requirements, expanded scope, changes to frozen tests, dependencies and model/tool selection.
One recovery round by default returns to a clean implementation checkpoint. Architect recovery
may revise the design/registry and split behaviour into ordered scoped steps, but must preserve
original scope, invariants and acceptance. Tester recovery may add tests, never weaken or replace
frozen tests. A new red check and independent preflight are mandatory before renewed implementation.
Each step is commissioned separately with an explicit allowed file list and local acceptance;
structural checks run on the changed files. Intermediate work is not independently accepted:
all original tests, full architecture audit, mandatory quality gates and final tester/reviewer vetoes
still apply to the combined result. Steps are bounded (six by default), as are correction rounds.
PI process/invalid wire-response failures receive a bounded retry with per-attempt evidence.
The requester receives an explicit diagnosis when recovery fails. No automatic model switching,
policy rewriting, task scheduling or persistent learning is authorized.

## ENG-022 — duplication and reuse

One authoritative implementation per business behaviour. Architect searches existing code across the
repository before designing new behaviour and names reusable interfaces/implementations. Developer
reuses or consolidates within approved scope. Reviewer explicitly compares equivalent responsibilities,
including differently named methods, SQL queries, state transitions, validation and error handling,
at intake, preflight and final acceptance. Unresolved duplication is a rejection, not a suggestion.
The shared repository audit rejects repeated substantial Python statement blocks (four statements,
at least 60 AST nodes by default), ignoring formatting and consistent local-name renaming while
preserving attributes, external names and literals. This is a conservative clone detector, not
semantic equivalence analysis. Trivial forwarding methods, test fixtures and independent example
projects are not compared as production clones. Each example is audited within its own project.
Similar code with genuinely different business semantics must not be coupled artificially. Do not
introduce general-purpose utility dumping grounds or merge unrelated responsibilities. Prefer reuse
through the established interfaces and composition. Any consolidation outside approved authority
requires requester approval; existing noncompliance follows mandatory normalization. All tests and
original acceptance remain binding. No agent can waive the duplicate-block gate.

The shared syntax validation path for both application and test methods is consolidated, rather
than separately implementing the same parse/inspect/reject sequence in Standards.

### Independent review report integrity

An approval must contain an exactly empty findings list, all affirmative checks and complete evidence.
Positive observations belong in evidence, not findings. A rejection must identify actual unresolved
deficiencies. Cite only inspected files and symbols (distinguish planned paths from existing files).
A contradictory or invalid typed reviewer report is not an engineering rejection: journal it and allow
one fresh independent report with a diagnostic and unchanged assignment evidence. Never sanitize or
flip the original verdict. Exhaustion blocks and escalates without authorizing normalization or
feature work. Genuine valid rejections retain all existing authority and acceptance consequences.

## Role separation and fault tolerance

The five roles retain exclusive decision responsibilities and a single Shared Bridge inference route.
An objectively invalid report must not authorize normalization or feature progression. A valid
Reviewer veto remains binding. No agent may perform another role's decision as a recovery measure.
Mechanical evidence establishes only checked facts, not semantic correctness. See FAULT_TOLERANCE_PLAN.md.

## Shared numbered agent checklist

All Architect, Tester, Developer and Reviewer commissions receive the same explicit ENG-001–022
checklist from `configuration/engineering_checklist.py`, followed by role-specific checks.
The Reviewer retains its existing mandatory evidence fields and independent veto. Other roles
check their own deliverables without adding self-certification fields or claiming commands ran.
The Specificator retains its focused behavioural prompt and inherited project constraints.
The checklist is presentation of the existing standards, not new authority, a new acceptance
gate, a substitute for mechanical validation, or a separate standards regime for tests.
