import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.trace_correction import TraceCorrection


class TraceRepair:
    def prepare(self, evidence: EvidenceContext, response: RoleResponse) -> EvidenceContext:
        specification = evidence.specification
        if (specification is None or not evidence.report_correction.startswith("Missing behaviour evidence: ")
                or not isinstance(response, (ArchitectPlan, FileProposal, Review, TestAssessment))):
            return replace(evidence, rejected_report=None, missing_trace_ids=())
        known = {item.id for item in response.trace}
        focus = evidence.active_behaviour
        required = (focus,) if focus is not None else specification.behaviours
        missing = tuple(item.id for item in required if item.id not in known)
        return replace(evidence, rejected_report=response, missing_trace_ids=missing)

    def resolve(self, request: RoleRequest, response: RoleResponse) -> RoleResponse:
        if not isinstance(response, TraceCorrection):
            return response
        previous = request.evidence.rejected_report
        missing = request.evidence.missing_trace_ids
        additions = response.trace_additions
        identifiers = tuple(item.id for item in additions)
        if (not missing or not isinstance(previous, (ArchitectPlan, FileProposal, Review, TestAssessment))
                or len(identifiers) != len(missing) or set(identifiers) != set(missing)
                or any(not item.evidence.strip() for item in additions)):
            # An unsolicited or invalid patch is not an ordinary valid role report.
            # Let the normal report validation and bounded failure path reject it.
            return response
        assembled = replace(previous, trace=(*previous.trace, *additions))
        request.journal.record("trace-assembled", json.dumps({
            "role": request.role.value, "phase": request.evidence.phase,
            "added_ids": identifiers, "report": asdict(assembled)}))
        return assembled
