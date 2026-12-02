from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_obligation_review import V2ObligationReview


@dataclass(frozen=True)
class V2CampaignReview:
    requirements_complete: bool
    constraints_preserved: bool
    integration_correct: bool
    reason: str
    obligations: tuple[V2ObligationReview, ...]
