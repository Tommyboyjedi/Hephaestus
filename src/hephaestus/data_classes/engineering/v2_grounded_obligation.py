from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_requirement_quote import V2RequirementQuote
from hephaestus.enums.v2_obligation_kind import V2ObligationKind


@dataclass(frozen=True)
class V2GroundedObligation:
    id: str
    kind: V2ObligationKind
    ground: V2RequirementQuote
