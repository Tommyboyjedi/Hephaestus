from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.request_span import RequestSpan
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.exceptions.engineering_error import EngineeringError


class BehaviourTraceability:
    def index(self, task: str) -> tuple[RequestSpan, ...]:
        lines = task.splitlines(keepends=True)
        has_title = self._has_document_title(lines)
        return tuple(RequestSpan(f"REQ-{number:03d}", line, not (number == 1 and has_title))
                     for number, line in enumerate(lines, 1) if line.strip())

    def _has_document_title(self, lines: list[str]) -> bool:
        # Only a leading top-level ATX heading separated from a nonblank body.
        # All other lines, including embedded headings, retain mandatory coverage.
        return (len(lines) >= 3 and lines[0].startswith("# ") and bool(lines[0][2:].strip())
                and not lines[1].strip() and any(line.strip() for line in lines[2:]))

    def validate(self, request: RoleRequest, response: RoleResponse) -> None:
        if isinstance(response, BehaviourSpecification):
            self._specification(request, response)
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
        focus, tree = request.evidence.active_behaviour, request.evidence.behaviour_tree
        if focus is not None:
            node = next((item for item in tree.nodes if item.behaviour == focus), None) if tree else None
            completed = {item.behaviour_id for item in request.evidence.completed_behaviours}
            closing = request.evidence.parent_closure
            if (node is None or closing != bool(node.child_ids)
                    or closing and not set(node.child_ids) <= completed):
                raise EngineeringError("Focused commission requires an existing leaf or verified children")
        required = {focus.id} if focus is not None else {item.id for item in specification.behaviours}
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

    def _specification(self, request: RoleRequest, specification: BehaviourSpecification) -> None:
        index = request.evidence.request_index
        if not index or index != self.index(request.evidence.task):
            raise EngineeringError("Request index is absent or does not match the original task")
        known = {span.id for span in index}
        required = {span.id for span in index if span.coverage_required}
        errors: list[str] = []
        if not specification.behaviours:
            errors.append("Specification must contain at least one observable behaviour")
        identifiers = tuple(item.id for item in specification.behaviours)
        expected = tuple(f"BH-{i:03d}" for i in range(1, len(identifiers) + 1))
        if identifiers != expected:
            errors.append("Behaviour IDs must be unique and sequential starting at BH-001")
        seen: set[tuple[str, str, str]] = set()
        covered: set[str] = set()
        for item in specification.behaviours:
            scenario = (item.given, item.when, item.then)
            if not all(value.strip() for value in scenario) or scenario in seen:
                errors.append("Invalid or duplicated behaviour: " + item.id)
            seen.add(scenario)
            if not item.request_refs:
                errors.append(item.id + ": missing request references")
            errors.extend(self._reference_errors(item.request_refs, (known, item.id)))
            covered.update(item.request_refs)
        errors.extend(self._reference_errors(specification.constraint_refs, (known, "constraint_refs")))
        covered.update(specification.constraint_refs)
        if required - covered:
            errors.append("Unaccounted request spans: " + ", ".join(sorted(required - covered)))
        if errors:
            raise EngineeringError("; ".join(errors))

    def _reference_errors(self, refs: tuple[str, ...], scope: tuple[set[str], str]) -> list[str]:
        known, label = scope
        errors = []
        if len(set(refs)) != len(refs):
            errors.append(label + ": duplicate request references")
        if set(refs) - known:
            errors.append(label + ": unknown request references: " + ", ".join(sorted(set(refs) - known)))
        return errors
