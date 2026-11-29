"""Pure validation and routing rules; no role can grant itself new authority."""

from .domain import EngineeringError, Role

ROUTES: dict[Role, frozenset[str]] = {
    Role.ARCHITECT: frozenset({"operator"}),
    Role.TESTER: frozenset({"architect", "operator"}),
    Role.DEVELOPER: frozenset({"architect", "tester", "reviewer", "operator"}),
    Role.REVIEWER: frozenset({"architect", "tester", "operator"}),
}


def escalation(role: Role, response: dict[str, object]) -> tuple[str, str] | None:
    if "blocked" in response:
        if set(response) != {"blocked"} or not nonempty(response["blocked"]):
            raise EngineeringError("Invalid blocker response")
        label = {
            Role.ARCHITECT: "Architect did not produce design",
            Role.DEVELOPER: "Developer reported a blocker",
        }.get(role, role.value + " reported a blocker")
        return "operator", label + ": " + str(response["blocked"])
    if "escalation" not in response:
        return None
    raw = response["escalation"]
    if (set(response) != {"escalation"} or not isinstance(raw, dict)
            or set(raw) != {"target", "reason"}):
        raise EngineeringError("Escalation cannot be combined with a proposal")
    target, reason = raw["target"], raw["reason"]
    if not isinstance(target, str) or target not in ROUTES[role] or not nonempty(reason):
        raise EngineeringError("Unauthorized or malformed escalation from " + role.value)
    return target, str(reason)


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def text_list(value: object) -> bool:
    return isinstance(value, list) and all(nonempty(item) for item in value)


def review_evidence(response: dict[str, object]) -> bool:
    evidence = response.get("evidence")
    return (isinstance(evidence, dict) and set(evidence) == {*"SOLID", "polymorphism", "tests"}
            and all(nonempty(item) for item in evidence.values()))


def validate_report(role: Role, response: dict[str, object]) -> None:
    if role == Role.ARCHITECT:
        valid = (set(response) == {"design", "contracts", "invariants", "acceptance"}
                 and nonempty(response["design"]) and isinstance(response["contracts"], list)
                 and text_list(response["invariants"]) and bool(response["invariants"])
                 and text_list(response["acceptance"]) and bool(response["acceptance"]))
    elif role in (Role.TESTER, Role.DEVELOPER):
        key = "rationale" if role == Role.TESTER else "summary"
        valid = (set(response) == {key, "files"} and nonempty(response[key])
                 and isinstance(response["files"], list))
    else:
        solid = response.get("solid")
        valid = (set(response) == {"verdict", "findings", "solid", "polymorphism",
                                   "test_adequacy", "evidence"}
                 and response["verdict"] in ("approve", "reject")
                 and text_list(response["findings"]) and review_evidence(response)
                 and isinstance(solid, dict) and set(solid) == set("SOLID")
                 and all(type(value) is bool for value in solid.values())
                 and type(response["polymorphism"]) is bool
                 and type(response["test_adequacy"]) is bool
                 and (response["verdict"] != "reject" or bool(response["findings"])))
    if not valid:
        raise EngineeringError("Invalid " + role.value + " report schema")


def validate_advice(response: dict[str, object]) -> None:
    if (set(response) != {"advice", "requires_operator"} or not nonempty(response["advice"])
            or type(response["requires_operator"]) is not bool):
        raise EngineeringError("Invalid consultation response")
