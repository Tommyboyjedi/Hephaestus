from dataclasses import dataclass

from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role


@dataclass(frozen=True)
class RoleFailure:
    kind: FailureKind
    role: Role
    phase: str
    diagnostic: str
    correction: int
