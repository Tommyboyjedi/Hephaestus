from dataclasses import dataclass

from hephaestus.enums.v2_obligation_kind import V2ObligationKind


@dataclass(frozen=True)
class V2ObligationIntent:
    kind: V2ObligationKind
    requirement: str
