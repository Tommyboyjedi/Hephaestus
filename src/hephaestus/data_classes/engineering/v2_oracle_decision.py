from dataclasses import dataclass


@dataclass(frozen=True)
class V2OracleDecision:
    correct_expectations: bool
    relevant_to_behaviour: bool
    can_execute_after_implementation: bool
    reason: str
