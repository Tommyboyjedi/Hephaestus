from dataclasses import dataclass


@dataclass(frozen=True)
class V2FinalDecision:
    correct_behaviour: bool
    preserves_contracts: bool
    tests_adequate: bool
    reason: str
