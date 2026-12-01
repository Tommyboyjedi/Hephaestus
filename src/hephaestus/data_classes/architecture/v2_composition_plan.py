from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_composition_intent import V2CompositionIntent


@dataclass(frozen=True)
class V2CompositionPlan:
    """Explicit operator-approved auxiliary file authority and semantic intent."""

    protocol_path: str
    implementation_path: str
    import_root: str
    intent: V2CompositionIntent
