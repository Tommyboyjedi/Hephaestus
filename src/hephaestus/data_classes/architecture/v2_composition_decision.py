from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_intent import V2CompositionIntent


@dataclass(frozen=True)
class V2CompositionDecision:
    binding: V2BindingChoice
    intent: V2CompositionIntent
