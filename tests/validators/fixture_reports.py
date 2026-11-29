import json

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.role_reports import RoleReports


class FixtureReports:
    @staticmethod
    def contracts(serialized: str) -> tuple[Contract, ...]:
        report = ReportCodec(PayloadParser()).decode(json.dumps({
            "design": "fixture", "contracts": json.loads(serialized), "source_paths": ["service.py"],
            "invariants": ["fixture"], "acceptance": ["fixture"]}))
        assert isinstance(report, ArchitectPlan)
        return report.contracts

    @staticmethod
    def approved(serialized: str) -> bool:
        try:
            return RoleReports(ReviewCriteria()).review_approved(
                ReportCodec(PayloadParser()).decode(serialized))
        except EngineeringError:
            return False
