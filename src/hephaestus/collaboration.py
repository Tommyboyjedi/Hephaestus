"""Pure validation and routing rules; no role can grant itself new authority."""

from types import MappingProxyType

from .domain import EngineeringError, Role
from .policy import Policy, matches, protected, safe_path

ENGINEERING_RULES = tuple(f"ENG-{number:03d}" for number in range(1, 17))

ROUTES = MappingProxyType({
    Role.ARCHITECT: frozenset({"operator"}),
    Role.TESTER: frozenset({"architect", "operator"}),
    Role.DEVELOPER: frozenset({"architect", "tester", "reviewer", "operator"}),
    Role.REVIEWER: frozenset({"architect", "tester", "operator"}),
})


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def text_list(value: object) -> bool:
    return isinstance(value, list) and all(nonempty(item) for item in value)


class RoleReports:
    """Validate role handovers and evaluate their independent verdicts."""

    def validate_report(self, role_phase: tuple[Role, str],
                        response: dict[str, object]) -> None:
        role, phase = role_phase
        validators = {
            Role.ARCHITECT: self._architect,
            Role.TESTER: self._test_review if phase == "test_review" else self._test_design,
            Role.DEVELOPER: self._developer,
            Role.REVIEWER: self._reviewer,
        }
        if not validators[role](response):
            raise EngineeringError("Invalid " + role.value + " report schema")

    def _architect(self, response: dict[str, object]) -> bool:
        return (set(response) == {"design", "contracts", "invariants", "acceptance", "source_paths"}
                and nonempty(response["design"]) and isinstance(response["contracts"], list)
                and text_list(response["invariants"]) and bool(response["invariants"])
                and text_list(response["acceptance"]) and bool(response["acceptance"])
                and text_list(response["source_paths"]) and bool(response["source_paths"]))

    def _test_review(self, response: dict[str, object]) -> bool:
        return (set(response) == {"verdict", "findings", "evidence"}
                and response["verdict"] in ("pass", "fail")
                and text_list(response["findings"]) and nonempty(response["evidence"])
                and (response["verdict"] != "fail" or bool(response["findings"])))

    def _test_design(self, response: dict[str, object]) -> bool:
        return self._proposal(response, "rationale")

    def _developer(self, response: dict[str, object]) -> bool:
        return self._proposal(response, "summary")

    def _proposal(self, response: dict[str, object], key: str) -> bool:
        return (set(response) == {key, "files"} and nonempty(response[key])
                and isinstance(response["files"], list))

    def _reviewer(self, response: dict[str, object]) -> bool:
        solid = response.get("solid")
        return (set(response) == {"verdict", "findings", "solid", "polymorphism",
                                  "test_adequacy", "engineering_compliant", "evidence"}
                and response["verdict"] in ("approve", "reject")
                and text_list(response["findings"]) and self._review_evidence(response)
                and isinstance(solid, dict) and set(solid) == set("SOLID")
                and all(type(value) is bool for value in solid.values())
                and type(response["polymorphism"]) is bool
                and type(response["test_adequacy"]) is bool
                and type(response["engineering_compliant"]) is bool
                and (response["verdict"] != "reject" or bool(response["findings"])))

    def _review_evidence(self, response: dict[str, object]) -> bool:
        evidence = response.get("evidence")
        return (isinstance(evidence, dict) and set(evidence) == {*"SOLID", "polymorphism", "tests", *ENGINEERING_RULES}
                and all(nonempty(item) for item in evidence.values()))

    def validate_advice(self, response: dict[str, object]) -> None:
        if (set(response) != {"advice", "requires_operator"} or not nonempty(response["advice"])
                or type(response["requires_operator"]) is not bool):
            raise EngineeringError("Invalid consultation response")

    def test_approved(self, response: dict[str, object]) -> bool:
        return (response.get("verdict") == "pass" and response.get("findings") == []
                and nonempty(response.get("evidence")))

    def review_approved(self, review: dict[str, object]) -> bool:
        solid = review.get("solid")
        return (review.get("verdict") == "approve" and review.get("findings") == []
                and isinstance(solid, dict) and set(solid) == set("SOLID")
                and all(value is True for value in solid.values())
                and review.get("polymorphism") is True and review.get("test_adequacy") is True
                and review.get("engineering_compliant") is True
                and self._review_evidence(review))


class RoleAuthority:
    """Enforce role routing and approved implementation scope."""

    def escalation(self, role: Role, response: dict[str, object]) -> tuple[str, str] | None:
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

    def approved_scope(self, raw: object, policy: Policy) -> tuple[str, ...]:
        if not isinstance(raw, list) or not raw:
            raise EngineeringError("Architect must identify exact approved source paths")
        scope: list[str] = []
        for name in raw:
            if not isinstance(name, str):
                raise EngineeringError("Invalid architectural source path")
            safe_path(name)
            if (name in scope or any(char in name for char in "*?[]")
                    or not matches(name, policy.source) or matches(name, policy.tests)
                    or protected(name) or matches(name, policy.immutable) or name in policy.authority):
                raise EngineeringError("Architect source path outside operator authority: " + name)
            scope.append(name)
        return tuple(scope)

    def validate_source_proposal(self, response: dict[str, object], scope: tuple[str, ...]) -> None:
        raw = response.get("files")
        if not isinstance(raw, list) or not raw:
            raise EngineeringError("Empty developer proposal")
        for item in raw:
            if not isinstance(item, dict) or item.get("path") not in scope:
                raise EngineeringError("Developer proposal outside approved architectural scope")
