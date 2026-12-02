from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_requirement_quote import V2RequirementQuote


@dataclass(frozen=True)
class V2FunctionalIntent:
    given: str
    when: str
    then: str
    requirements: tuple[V2RequirementQuote, ...]
