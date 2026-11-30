from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.exceptions.engineering_error import EngineeringError


class BehaviourTraceability:
    def validate(self, request: RoleRequest, response: RoleResponse) -> None:
        if isinstance(response, BehaviourSpecification):
            self._specification(request.evidence.task, response)
            return
        if not isinstance(response, (ArchitectPlan, FileProposal, Review, TestAssessment)):
            return
        phase, specification = request.evidence.phase, request.evidence.specification
        if phase.startswith("normalization_") or phase == "intake_review":
            if response.trace:
                raise EngineeringError("Behaviour trace not permitted before feature specification")
            return
        if specification is None:
            raise EngineeringError("Missing frozen behavioural specification")
        required = {item.id for item in specification.behaviours}
        identifiers = [item.id for item in response.trace]
        actual = set(identifiers)
        if (len(identifiers) != len(actual) or not actual <= required
                or any(not item.evidence.strip() for item in response.trace)):
            raise EngineeringError("Behaviour trace contains duplicate, unknown or empty evidence")
        negative = (isinstance(response, Review) and response.verdict == "reject"
                    or isinstance(response, TestAssessment) and response.verdict == "fail")
        if negative:
            return
        if phase == "implementation_step":
            if not actual:
                raise EngineeringError("Implementation step must identify its behaviour evidence")
            return
        if actual != required:
            raise EngineeringError("Missing behaviour evidence: " + ", ".join(sorted(required - actual)))

    def _specification(self, task: str, specification: BehaviourSpecification) -> None:
        if not specification.behaviours:
            raise EngineeringError("Specification must contain at least one observable behaviour")
        identifiers = tuple(item.id for item in specification.behaviours)
        expected = tuple(f"BH-{i:03d}" for i in range(1, len(identifiers) + 1))
        if identifiers != expected:
            raise EngineeringError("Behaviour IDs must be unique and sequential starting at BH-001")
        seen: set[tuple[str, str, str]] = set()
        for item in specification.behaviours:
            scenario = (item.given, item.when, item.then)
            if (not all(value.strip() for value in scenario) or scenario in seen
                    or not item.request_excerpt.strip() or item.request_excerpt not in task):
                raise EngineeringError("Invalid, duplicated or ungrounded behaviour: " + item.id)
            seen.add(scenario)
        if (len(set(specification.constraints)) != len(specification.constraints)
                or any(not item.strip() or item not in task for item in specification.constraints)):
            raise EngineeringError("Specification constraints must be exact original request excerpts")
