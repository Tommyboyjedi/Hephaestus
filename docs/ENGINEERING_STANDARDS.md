# Hephaestus engineering standards

Mandatory for production source: SOLID, composition over inheritance, typed structural Protocol
interfaces with actual consumers, explicit injection, central composition, 100 physical lines
per class and at most two substantive parameters per method. Value/request objects, enums and
controlled exceptions are explicitly listed with reasons in architecture.json. Pure functions and
standalone AST/CLI tooling may be used for small stateless transformations and entry points;
they must not conceal stateful behavioural services. No implicit exception for new classes.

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
method arity and explicit contracts on new classes. The consumer must actually dispatch through
an injected interface, and must not directly construct the named implementation. Exceptions are
operator-owned. This is intentionally a conservative Python subset; framework-specific patterns
require explicit approval rather than silent bypasses.

Concrete implementation inheritance and duplicate contract registrations are rejected by the
target structural checker. The self-audit also rejects mutable dataclass exceptions and entries
that overlap an interface and an exception. These are structural checks, not semantic proofs.

Modified concrete classes, including legacy components, must have a real contract or explicit
operator-approved exception. The self-audit checks the exact registered parameter, local or
field annotation at the consuming boundary; a reference elsewhere in the module is insufficient.
