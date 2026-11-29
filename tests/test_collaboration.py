import pytest

from hephaestus.collaboration import RoleAuthority, RoleReports
from hephaestus.domain import EngineeringError, Role
from hephaestus.policy import Policy


@pytest.mark.parametrize(("role", "target"), [
    (Role.ARCHITECT, "operator"), (Role.TESTER, "architect"),
    (Role.DEVELOPER, "reviewer"), (Role.DEVELOPER, "tester"),
    (Role.REVIEWER, "tester"), (Role.REVIEWER, "architect"),
])
def test_authorized_routes(role: Role, target: str) -> None:
    assert RoleAuthority().escalation(role, {"escalation": {"target": target, "reason": "why?"}}) == (
        target, "why?")


@pytest.mark.parametrize(("role", "response"), [
    (Role.ARCHITECT, {"escalation": {"target": "developer", "reason": "do it"}}),
    (Role.TESTER, {"escalation": {"target": "tester", "reason": "loop"}}),
    (Role.DEVELOPER, {"escalation": {"target": "architect", "reason": ""}}),
    (Role.REVIEWER, {"escalation": {"target": "developer", "reason": "do it"}}),
    (Role.DEVELOPER, {"escalation": {"target": "operator", "reason": "why"}, "files": []}),
    (Role.DEVELOPER, {"blocked": ""}),
    (Role.TESTER, {"escalation": []}),
])
def test_unauthorized_routes(role: Role, response: dict[str, object]) -> None:
    with pytest.raises(EngineeringError):
        RoleAuthority().escalation(role, response)


@pytest.mark.parametrize("role", list(Role))
def test_no_cross_role_proposals(role: Role) -> None:
    with pytest.raises(EngineeringError, match="report schema"):
        RoleReports().validate_report((role, "assignment"), {"files": [], "verdict": "approve"})


def test_advice_cannot_write() -> None:
    RoleReports().validate_advice({"advice": "clarify", "requires_operator": False})
    with pytest.raises(EngineeringError):
        RoleReports().validate_advice({"advice": "clarify", "requires_operator": False, "files": []})


@pytest.mark.parametrize("scope", [[], ["src/*"], ["tests/test_new.py"],
                                   ["../escape.py"], ["src/x.py", "src/x.py"],
                                   ["src/locked.py"], ["src/policy.md"]])
def test_architect_cannot_expand_operator_scope(scope: list[str]) -> None:
    policy = Policy(("src/*",), ("tests/*",), ("src/locked.py",), (("true",),),
                    ("false",), (1,), (), 3, 10, ("src/policy.md",))
    with pytest.raises(EngineeringError):
        RoleAuthority().approved_scope(scope, policy)


def test_tester_final_report_cannot_propose_writes() -> None:
    report = {"verdict": "pass", "findings": [], "evidence": "test_x"}
    RoleReports().validate_report((Role.TESTER, "test_review"), report)
    assert RoleReports().test_approved(report)
    with pytest.raises(EngineeringError):
        RoleReports().validate_report((Role.TESTER, "test_review"), {**report, "files": []})
    assert not RoleReports().test_approved({**report, "findings": ["defect"]})


def test_proposal_cannot_be_empty() -> None:
    with pytest.raises(EngineeringError, match="Empty"):
        RoleAuthority().validate_source_proposal({"files": []}, ("src/value.py",))
