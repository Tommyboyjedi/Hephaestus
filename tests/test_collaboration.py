import pytest

from hephaestus.collaboration import escalation, validate_advice, validate_report
from hephaestus.domain import EngineeringError, Role


@pytest.mark.parametrize(("role", "target"), [
    (Role.ARCHITECT, "operator"), (Role.TESTER, "architect"),
    (Role.DEVELOPER, "reviewer"), (Role.DEVELOPER, "tester"),
    (Role.REVIEWER, "tester"), (Role.REVIEWER, "architect"),
])
def test_authorized_routes(role: Role, target: str) -> None:
    assert escalation(role, {"escalation": {"target": target, "reason": "why?"}}) == (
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
        escalation(role, response)


@pytest.mark.parametrize("role", list(Role))
def test_no_cross_role_proposals(role: Role) -> None:
    with pytest.raises(EngineeringError, match="report schema"):
        validate_report(role, {"files": [], "verdict": "approve"})


def test_advice_cannot_write() -> None:
    validate_advice({"advice": "clarify", "requires_operator": False})
    with pytest.raises(EngineeringError):
        validate_advice({"advice": "clarify", "requires_operator": False, "files": []})
