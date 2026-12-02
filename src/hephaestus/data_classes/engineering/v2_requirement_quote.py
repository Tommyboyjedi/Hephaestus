from dataclasses import dataclass


@dataclass(frozen=True)
class V2RequirementQuote:
    requirement: str
    excerpt: str
