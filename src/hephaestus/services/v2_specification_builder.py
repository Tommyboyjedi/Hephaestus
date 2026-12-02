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
        spans = tuple(span for index, paragraph in enumerate(re.finditer(
            r"\S[\s\S]*?(?=\r?\n[ \t]*\r?\n|\Z)", task), 1)
            for span in self._clauses(paragraph, f"REQ-{index:03d}"))
        if not spans:
            raise EngineeringError("V2 task requires at least one requirement span")
        if "".join("".join(item.text.split()) for item in spans) != "".join(task.split()):
            raise EngineeringError("V2 requirement spans did not preserve original task")
        if any(task[item.start:item.end] != item.text for item in spans):
            raise EngineeringError("V2 requirement clause offsets differ from original task")
        return spans

    def _clauses(self, paragraph: re.Match[str], parent: str) -> tuple[V2RequirementSpan, ...]:
        source = paragraph.group()
        # Dots inside names and decimals are not sentence boundaries. Consume
        # quoted text and inline code before considering punctuation + whitespace.
        pattern = r"""`[^`]*`|"[^"]*"|(?<!\w)'[^'\n]*'(?!\w)|(?<!\b[A-Za-z]\.)(?<=[.!?;])\s+"""
        boundaries = (0, *(match.end() for match in re.finditer(pattern, source)
                          if match.group().isspace()), len(source))
        clauses = []
        for start, end in zip(boundaries, boundaries[1:], strict=False):
            part = source[start:end]
            text = part.strip()
            if text:
                offset = paragraph.start() + start + len(part) - len(part.lstrip())
                clauses.append(V2RequirementSpan(f"{parent}.{len(clauses) + 1:02d}", offset,
                                                 offset + len(text), text))
        return tuple(clauses)

    def build(self, task: str, decision: V2SpecificationDecision) -> V2Specification:
        spans = self.spans(task)
        available = {span.id: span.text for span in spans}
        if not decision.behaviours:
            raise EngineeringError("V2 requires a nonempty set of minimal behaviours")
        obligations = self._obligations(decision, spans)
        reserved = {item.ground.requirement for item in obligations}
        context = set(self._references(decision.context, tuple(available)))
        covered = set(reserved)
        behaviours = []
        seen: set[tuple[str, str, str]] = set()
        for index, intent in enumerate(decision.behaviours, 1):
            scenario = (intent.given.strip(), intent.when.strip(), intent.then.strip())
            if not all(scenario) or scenario in seen:
                raise EngineeringError("V2 behaviour is empty or duplicated")
            seen.add(scenario)
            references = self._references(intent.requirements, tuple(available))
            if not references:
                raise EngineeringError("V2 behaviour requires original request grounding")
            overlap = set(references) & reserved
            if overlap:
                raise EngineeringError("V2 functional behaviour overlaps a controller obligation: " +
                                       ", ".join(sorted(overlap)))
            covered.update(references)
            behaviour = Behaviour(f"BH-{index:03d}", *scenario, "\n".join(available[item] for item in references))
            behaviours.append(V2GroundedBehaviour(behaviour, references))
        missing, conflicting = set(available) - covered - context, covered & context
        if missing or conflicting:
            raise EngineeringError("V2 specification clause coverage: missing [" + ", ".join(sorted(missing)) +
                                   "]; conflicting [" + ", ".join(sorted(conflicting)) + "]")
        return V2Specification(hashlib.sha256(task.encode()).hexdigest(), spans, tuple(behaviours),
                               obligations, decision.context)

    def _obligations(self, decision: V2SpecificationDecision,
                     spans: tuple[V2RequirementSpan, ...]) -> tuple[V2GroundedObligation, ...]:
        available = {span.id: span.text for span in spans}
        references = self._references(tuple(item.requirement for item in decision.constraints), tuple(available))
        return tuple(V2GroundedObligation(f"OB-{index:03d}", intent.kind,
                                        V2RequirementQuote(identifier, available[identifier]))
                     for index, (intent, identifier) in enumerate(zip(decision.constraints, references, strict=True), 1))

    def _references(self, values: tuple[str, ...], available: tuple[str, ...]) -> tuple[str, ...]:
        foreign = set(values) - set(available)
        if len(set(values)) != len(values) or foreign:
            raise EngineeringError("V2 requirement references must be unique and known; invalid: " +
                                   ", ".join(sorted(foreign)) + "; permitted IDs: " + ", ".join(available))
        return values
