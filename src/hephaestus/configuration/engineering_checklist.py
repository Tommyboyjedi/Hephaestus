from dataclasses import dataclass
from typing import ClassVar

from hephaestus.enums.role import Role


@dataclass(frozen=True)
class EngineeringChecklist:
    text: str = """MANDATORY ENGINEERING CHECKLIST — check every applicable item before submitting.
ENG-001 OOP: SOLID; all functions, helpers and entry points belong to classes.
ENG-002 Class size: maximum 100 physical lines from the class declaration.
ENG-003 Composition: no concrete inheritance or nominal Protocol inheritance. All concrete
behavioural classes require registered typed structural Protocols with actual injected consumers
and dispatch. Exact approved non-behavioural or framework exceptions only. Composition factories
may construct concrete implementations, including registered typed local consumers.
ENG-004 Parameters: maximum two substantive parameters per method, including optional and
keyword-only; no variadics. Only the approved pytest framework-injected argument exception.
ENG-005 Types: fully typed signatures; strict mypy; no Any, dictionary or Mapping parameters,
returns or DTO fields. Use typed records, including private methods and ports. Internal
dictionaries and local JSON serialization/parsing are permitted.
ENG-006 Branches: maximum three arms per if/elif/else chain or match.
ENG-007 Responsibility: cohesive classes and narrow interfaces; preserve SOLID and substitutability.
ENG-008 Configuration: named business thresholds and frozen typed configuration injected by
composition. No module-level values, mutable global state or unexplained business literals.
ENG-009 SQL-first: use database-side relational processing where applicable.
ENG-010 Persistence: no file-based operational databases; follow approved persistence policy.
ENG-011 Boundaries: explicit ports and dependency inversion; no hidden dependencies or changes
to approved authority. Reuse existing interfaces; existing Protocol definitions are frozen.
ENG-012 Stack: follow the operator-approved project stack; no unauthorized dependency additions.
ENG-013 Security: fail closed; no silent errors, leaked secrets or weakened safeguards.
ENG-014 TDD: meaningful independent red assertions for missing behaviour, actual green evidence
for already-satisfied behaviour, protected tests and cumulative regression verification.
ENG-015 Delivery: respect pinned baseline, exact approved paths, independent acceptance and
operator-controlled promotion. No changes to requirements, tests or gates outside role authority.
ENG-016 Maintainability: readable, minimal code, no dead code or unused imports. Comply with
mandatory Ruff checks (Python 3.14 target, 100-character line length); avoid redundant quoted
annotations and constant-name getattr calls. Never add lint suppressions to bypass defects.
ENG-017 Classification: src/<application>/<category>/ or <application>/<category>/.
Categories: data_classes, interfaces, services, controllers, repositories, adapters,
validators, configuration, factories, enums, exceptions, entrypoints.
ENG-018 Modules: one class per snake_case filename matching the class name; only empty/docstring
__init__.py and named type alias modules in data_classes are exceptions.
ENG-019 Dependency direction: only factories import concrete production service packages.
Other production classes depend on interfaces, typed records, configuration, enums and
exceptions. Test imports of the actual subject under test and test doubles are permitted.
ENG-020 Cohesion: group related responsibilities; no utils, helpers, common or misc packages.
ENG-021 Tests: mirror source classifications under tests/<category>/; one test class per file.
Architect approves compliant paths. Preserve existing tests and accepted test methods.
ENG-022 Reuse: one authoritative implementation per business behaviour. Search for equivalents
and consolidate through existing typed interfaces; never merge distinct business policies.
MANDATORY GATES: Ruff, strict mypy, full pytest with 90% branch coverage, shared registry audit
and secret scan. Requester verification is additional, never a substitute. Check all applicable
items against your own deliverable; do not claim that a command ran unless evidence proves it.
Do not add checklist keys or prose to the specified response schema. Never weaken established
contracts or tests."""
    focus: ClassVar[dict[Role, str]] = {
        Role.ARCHITECT: """DESIGN CHECK: verify class responsibilities and sizes, actual typed Protocol
consumers, exact permitted paths, package/dependency direction, reused components,
registry entries and independently testable acceptance. Do not prescribe noncompliant code.""",
        Role.TESTER: """TESTER CHECK: before submitting tests, inspect every new method and import.
Check used imports (F401), valid annotations (UP037), direct attribute access instead of
constant getattr (B009), class size, typed signatures, mirrored paths, assertion-before-import
for missing source and byte-for-byte preservation of accepted tests. No unused setup, helper
or lint suppression. During review assess actual evidence, not intended success.""",
        Role.DEVELOPER: """DEVELOPER CHECK: inspect every changed file for unused imports, typing,
class size, parameter and branch limits, structural contracts without Protocol inheritance,
injected actual consumers, duplicate logic, error handling and exact approved paths.
Never fix a failing gate by editing frozen tests or verification policy.""",
        Role.REVIEWER: """REVIEWER CHECK: independently evaluate every numbered item at the current
phase and cite concrete evidence in each existing ENG-001–022 field in review reports.
For inapplicable rules explain why; do not assume future code or command execution.
For consultations and other report schemas retain their specified response format.""",
    }
