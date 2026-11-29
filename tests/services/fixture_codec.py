from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.enums.role import Role
from hephaestus.services.role_reports import RoleReports


class FixtureCodec:
    @staticmethod
    def advice(serialized: str) -> None:
        RoleReports(ReviewCriteria()).validate_advice(
            ReportCodec(PayloadParser()).decode(serialized))

    @staticmethod
    def approved(serialized: str) -> bool:
        return RoleReports(ReviewCriteria()).test_approved(
            ReportCodec(PayloadParser()).decode(serialized))

    @staticmethod
    def validate(serialized: str) -> None:
        RoleReports(ReviewCriteria()).validate_report((Role.TESTER, "test_review"),
            ReportCodec(PayloadParser()).decode(serialized))
