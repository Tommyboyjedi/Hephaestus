from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_functional_intent import V2FunctionalIntent
from hephaestus.data_classes.engineering.v2_obligation_intent import V2ObligationIntent


@dataclass(frozen=True)
class V2SpecificationDecision:
    behaviours: tuple[V2FunctionalIntent, ...]
    constraints: tuple[V2ObligationIntent, ...]
    context: tuple[str, ...]
