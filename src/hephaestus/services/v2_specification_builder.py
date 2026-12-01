import hashlib
import re

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_grounded_behaviour import V2GroundedBehaviour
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
        if not spans or len(spans) > self.limits.role_invocations:
            raise EngineeringError("V2 task exceeds bounded requirement span count")
        if "".join("".join(item.text.split()) for item in spans) != "".join(task.split()):
            raise EngineeringError("V2 requirement spans did not preserve original task")
        return spans

    def build(self, task: str, decision: V2SpecificationDecision) -> V2Specification:
        spans = self.spans(task)
        available = {span.id: span.text for span in spans}
        if not 1 <= len(decision.behaviours) <= self.limits.behaviour_steps:
            raise EngineeringError("V2 requires a bounded nonempty set of minimal behaviours")
        covered = set(self._references(decision.constraints, tuple(available)))
        context = set(self._references(decision.context, tuple(available)))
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
            covered.update(references)
            behaviour = Behaviour(f"BH-{index:03d}", *scenario, available[references[0]])
            behaviours.append(V2GroundedBehaviour(behaviour, references))
        if covered & context or covered | context != set(available):
            raise EngineeringError("V2 specification contains unclassified or conflicting requirement spans")
        return V2Specification(hashlib.sha256(task.encode()).hexdigest(), spans, tuple(behaviours),
                               decision.constraints, decision.context)

    def _references(self, values: tuple[str, ...], available: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(values)) != len(values) or not set(values) <= set(available):
            raise EngineeringError("V2 requirement references must be unique and known")
        return values
