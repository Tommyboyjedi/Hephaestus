from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class RoleAuthority:
    def escalation(self, role: Role, response: RoleResponse) -> Escalation | None:
        if not isinstance(response, Escalation):
            return None
        routes = {
            Role.ARCHITECT: frozenset({"operator"}),
            Role.TESTER: frozenset({"architect", "operator"}),
            Role.DEVELOPER: frozenset({"architect", "tester", "reviewer", "operator"}),
            Role.REVIEWER: frozenset({"architect", "tester", "operator"}),
        }
        if response.target not in routes[role] or not response.reason.strip():
            raise EngineeringError("Unauthorized or malformed escalation from " + role.value)
        if response.legacy:
            label = {Role.ARCHITECT: "Architect did not produce design",
                     Role.DEVELOPER: "Developer reported a blocker"}.get(
                         role, role.value + " reported a blocker")
            return Escalation("operator", label + ": " + response.reason)
        return response

    def approved_scope(self, plan: ArchitectPlan, policy: Policy) -> tuple[str, ...]:
        scope: list[str] = []
        if not plan.source_paths:
            raise EngineeringError("Architect must identify exact approved source paths")
        for name in plan.source_paths:
            policy.safe_path(name)
            if (name in scope or any(char in name for char in "*?[]")
                    or not policy.matches(name, policy.source) or policy.matches(name, policy.tests)
                    or policy.is_protected(name)):
                raise EngineeringError("Architect source path outside operator authority: " + name)
            scope.append(name)
        self._validate_steps(plan, policy)
        return tuple(scope)

    def validate_source_proposal(self, response: RoleResponse, scope: tuple[str, ...]) -> None:
        if not isinstance(response, FileProposal) or not response.files:
            raise EngineeringError("Empty developer proposal")
        if any(item.path not in scope for item in response.files):
            raise EngineeringError("Developer proposal outside approved architectural scope")

    def _validate_steps(self, plan: ArchitectPlan, policy: Policy) -> None:
        if not plan.steps:
            return
        if len(plan.steps) > policy.limits.behaviour_steps:
            raise EngineeringError("Behaviour decomposition exceeds step budget")
        descriptions: set[str] = set()
        covered: set[str] = set()
        for step in plan.steps:
            if (not step.description.strip() or step.description in descriptions
                    or not step.acceptance or not all(item.strip() for item in step.acceptance)
                    or not step.source_paths or len(set(step.source_paths)) != len(step.source_paths)
                    or not set(step.source_paths) <= set(plan.source_paths)):
                raise EngineeringError("Invalid behavioural decomposition scope or acceptance")
            descriptions.add(step.description)
            covered.update(step.source_paths)
        if covered != set(plan.source_paths):
            raise EngineeringError("Behaviour decomposition does not cover approved source scope")
