import json

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.policy import Policy
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.role_authority import RoleAuthority
from hephaestus.services.role_reports import RoleReports
from tests.services.fixture_codec import FixtureCodec


class TestCollaboration:
    @pytest.mark.parametrize(("role", "target"), [
        (Role.ARCHITECT, "operator"), (Role.TESTER, "architect"),
        (Role.DEVELOPER, "reviewer"), (Role.DEVELOPER, "tester"),
        (Role.REVIEWER, "tester"), (Role.REVIEWER, "architect"),
    ])
    def test_authorized_routes(self, role: Role, target: str) -> None:
        assert RoleAuthority().escalation(role, Escalation(target, "why?")) == Escalation(target, "why?")

    @pytest.mark.parametrize(("role", "response"), [(role, json.dumps(response)) for role, response in [
        (Role.ARCHITECT, {"escalation": {"target": "developer", "reason": "do it"}}),
        (Role.TESTER, {"escalation": {"target": "tester", "reason": "loop"}}),
        (Role.DEVELOPER, {"escalation": {"target": "architect", "reason": ""}}),
        (Role.REVIEWER, {"escalation": {"target": "developer", "reason": "do it"}}),
        (Role.DEVELOPER, {"escalation": {"target": "operator", "reason": "why"}, "files": []}),
        (Role.DEVELOPER, {"blocked": ""}),
        (Role.TESTER, {"escalation": []}),
    ]])
    def test_unauthorized_routes(self, role: Role, response: str) -> None:
        with pytest.raises(EngineeringError):
            RoleAuthority().escalation(role, ReportCodec(PayloadParser()).decode(response))

    @pytest.mark.parametrize("role", list(Role))
    def test_no_cross_role_proposals(self, role: Role) -> None:
        with pytest.raises(EngineeringError, match="report schema"):
            RoleReports(ReviewCriteria()).validate_report((role, "assignment"),
                ReportCodec(PayloadParser()).decode('{"files":[],"verdict":"approve"}'))

    def test_advice_cannot_write(self) -> None:
        FixtureCodec.advice(json.dumps({"advice": "clarify", "requires_operator": False}))
        with pytest.raises(EngineeringError):
            FixtureCodec.advice(json.dumps({"advice": "clarify", "requires_operator": False, "files": []}))

    @pytest.mark.parametrize("scope", [[], ["src/*"], ["tests/test_new.py"],
                                       ["../escape.py"], ["src/x.py", "src/x.py"],
                                       ["src/locked.py"], ["src/policy.md"]])
    def test_architect_cannot_expand_operator_scope(self, scope: list[str]) -> None:
        policy = Policy(("src/*",), ("tests/*",), ("src/locked.py",), (("true",),),
                        ("false",), (1,), (), 3, 10, ("src/policy.md",))
        with pytest.raises(EngineeringError):
            RoleAuthority().approved_scope(ArchitectPlan("fixture", (), tuple(scope), ("i",), ("a",)), policy)

    def test_tester_final_report_cannot_propose_writes(self) -> None:
        report = {"verdict": "pass", "findings": [], "evidence": "test_x"}
        FixtureCodec.validate(json.dumps(report))
        assert FixtureCodec.approved(json.dumps(report))
        with pytest.raises(EngineeringError):
            FixtureCodec.validate(json.dumps({**report, "files": []}))
        assert not FixtureCodec.approved(json.dumps({**report, "findings": ["defect"]}))

    def test_proposal_cannot_be_empty(self) -> None:
        with pytest.raises(EngineeringError, match="Empty"):
            RoleAuthority().validate_source_proposal(ReportCodec(PayloadParser()).decode(
                '{"summary":"fixture","files":[]}'), ("src/value.py",))
