import hashlib
import re

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_grounded_behaviour import V2GroundedBehaviour
from hephaestus.data_classes.engineering.v2_grounded_obligation import V2GroundedObligation
from hephaestus.data_classes.engineering.v2_requirement_quote import V2RequirementQuote
from hephaestus.data_classes.engineering.v2_requirement_span import V2RequirementSpan
from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.exceptions.engineering_error import EngineeringError


class V2SpecificationBuilder:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def spans(self, task: str) -> tuple[V2RequirementSpan, ...]:
        if not task.strip() or len(task.encode()) > self.limits.authority_chars:
            raise EngineeringError("V2 task must be nonempty and bounded")
        spans = tuple(V2RequirementSpan(f"REQ-{index:03d}", match.start(), match.end(), match.group())
                      for index, match in enumerate(re.finditer(
                          r"\S[\s\S]*?(?=\r?\n[ \t]*\r?\n|\Z)", task), 1))
        if not spans:
            raise EngineeringError("V2 task requires at least one requirement span")
        if "".join("".join(item.text.split()) for item in spans) != "".join(task.split()):
            raise EngineeringError("V2 requirement spans did not preserve original task")
        return spans

    def build(self, task: str, decision: V2SpecificationDecision) -> V2Specification:
        spans = self.spans(task)
        available = {span.id: span.text for span in spans}
        if not decision.behaviours:
            raise EngineeringError("V2 requires a nonempty set of minimal behaviours")
        obligations = self._obligations(decision, spans)
        covered = {item.ground.requirement for item in obligations}
        reserved = tuple(item.ground for item in obligations)
        context = set(self._references(decision.context, tuple(available)))
        behaviours = []
        seen: set[tuple[str, str, str]] = set()
        for index, intent in enumerate(decision.behaviours, 1):
            scenario = (intent.given.strip(), intent.when.strip(), intent.then.strip())
            if not all(scenario) or scenario in seen:
                raise EngineeringError("V2 behaviour is empty or duplicated")
            seen.add(scenario)
            references = self._references(tuple(item.requirement for item in intent.requirements), tuple(available))
            if not references:
                raise EngineeringError("V2 behaviour requires original request grounding")
            grounds = tuple(self._quote(item, spans) for item in intent.requirements)
            if any(self._overlaps((item, other), available[item.requirement])
                   for item in grounds for other in reserved if item.requirement == other.requirement):
                raise EngineeringError("V2 functional behaviour overlaps a controller obligation")
            covered.update(references)
            behaviour = Behaviour(f"BH-{index:03d}", *scenario, "\n".join(item.excerpt for item in grounds))
            behaviours.append(V2GroundedBehaviour(behaviour, references))
        if covered & context or covered | context != set(available):
            raise EngineeringError("V2 specification contains unclassified or conflicting requirement spans")
        return V2Specification(hashlib.sha256(task.encode()).hexdigest(), spans, tuple(behaviours),
                               obligations, decision.context)

    def _obligations(self, decision: V2SpecificationDecision,
                     spans: tuple[V2RequirementSpan, ...]) -> tuple[V2GroundedObligation, ...]:
        result = []
        seen: set[tuple[str, str]] = set()
        for index, intent in enumerate(decision.constraints, 1):
            ground = self._quote(intent.ground, spans)
            identity = (ground.requirement, ground.excerpt)
            if identity in seen:
                raise EngineeringError("V2 controller obligation is duplicated")
            seen.add(identity)
            result.append(V2GroundedObligation(f"OB-{index:03d}", intent.kind, ground))
        return tuple(result)

    def _quote(self, quote: V2RequirementQuote, spans: tuple[V2RequirementSpan, ...]) -> V2RequirementQuote:
        self._references((quote.requirement,), tuple(span.id for span in spans))
        source = next(span.text for span in spans if span.id == quote.requirement)
        pattern = r"\s+".join(re.escape(part) for part in quote.excerpt.split())
        matches = tuple(re.finditer(pattern, source)) if pattern else ()
        if len(matches) != 1:
            raise EngineeringError("V2 requirement quote must identify exact, unambiguous original text: " + quote.requirement)
        return V2RequirementQuote(quote.requirement, matches[0].group())

    def _overlaps(self, pair: tuple[V2RequirementQuote, V2RequirementQuote], source: str) -> bool:
        first, second = pair
        a, b = source.index(first.excerpt), source.index(second.excerpt)
        return max(a, b) < min(a + len(first.excerpt), b + len(second.excerpt))

    def _references(self, values: tuple[str, ...], available: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(values)) != len(values) or not set(values) <= set(available):
            raise EngineeringError("V2 requirement references must be unique and known; permitted IDs: " +
                                   ", ".join(available))
        return values
