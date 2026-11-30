from dataclasses import dataclass


@dataclass(frozen=True)
class ComplianceFinding:
    rule: str
    diagnostic: str
