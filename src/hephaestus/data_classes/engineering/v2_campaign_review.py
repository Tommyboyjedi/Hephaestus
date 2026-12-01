from dataclasses import dataclass


@dataclass(frozen=True)
class V2CampaignReview:
    requirements_complete: bool
    constraints_preserved: bool
    integration_correct: bool
    reason: str
