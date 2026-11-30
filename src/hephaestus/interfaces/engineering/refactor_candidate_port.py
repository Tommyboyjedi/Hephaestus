from typing import Protocol

from hephaestus.data_classes.engineering.refactor_request import RefactorRequest
from hephaestus.data_classes.reports.behaviour_check import BehaviourCheck
from hephaestus.data_classes.reports.compliance_report import ComplianceReport
from hephaestus.data_classes.reports.file_proposal import FileProposal


class RefactorCandidatePort(Protocol):
    def assess(self, request: RefactorRequest) -> ComplianceReport: ...
    def apply(self, request: RefactorRequest, proposal: FileProposal) -> BehaviourCheck: ...
