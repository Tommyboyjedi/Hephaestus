from pathlib import PurePosixPath

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.v2_campaign_plan import V2CampaignPlan
from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest
from hephaestus.data_classes.engineering.v2_work_package import V2WorkPackage
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.exceptions.engineering_error import EngineeringError


class V2CampaignPlanner:
    def plan(self, request: V2CampaignPlanRequest) -> V2CampaignPlan:
        behaviours = request.specification.behaviours
        known = {item.behaviour.id for item in behaviours}
        if not behaviours or len(known) != len(behaviours):
            raise EngineeringError("V2 campaign requires unique frozen behaviours")
        targets = request.targets
        if not targets or len(targets) > request.policy.limits.behaviour_steps:
            raise EngineeringError("V2 campaign requires bounded approved targets")
        paths = tuple(path for target in targets for path in (*target.source_paths, target.test_path))
        if len(set(paths)) != len(paths):
            raise EngineeringError("V2 work targets must have distinct artifact paths")
        for target in targets:
            self._validate_target(target, request.policy)
        identifiers = tuple(f"WP-{index:03d}" for index in range(1, len(targets) + 1))
        assigned = {item.behaviour_id: item.target_id for item in request.assignments}
        if request.all_behaviours_to_single_target:
            if len(targets) != 1 or request.assignments:
                raise EngineeringError("V2 single-target authority requires exactly one target and no explicit assignments")
            assigned = {identifier: identifiers[0] for identifier in known}
        elif (len(assigned) != len(request.assignments) or set(assigned) != known
              or set(assigned.values()) != set(identifiers)):
            raise EngineeringError("V2 campaign assignment must cover each behaviour and approved target exactly")
        packages = tuple(V2WorkPackage(identifier, target, tuple(
            item for item in behaviours if assigned[item.behaviour.id] == identifier))
            for identifier, target in zip(identifiers, targets, strict=True))
        return V2CampaignPlan(request.specification, packages)

    def _validate_target(self, target: V2WorkTarget, policy: Policy) -> None:
        source, test = policy.safe_path(target.source_path), policy.safe_path(target.test_path)
        if (source.suffix != ".py" or test.suffix != ".py"
                or not policy.matches(target.source_path, policy.source)
                or not policy.matches(target.test_path, policy.tests)
                or policy.is_protected(target.source_path) or policy.is_protected(target.test_path)):
            raise EngineeringError("V2 campaign target exceeds approved artifact authority")
        if target.existing is not None and target.composition is not None:
            raise EngineeringError("V2 existing source and composition authority cannot be combined")
        for name in target.source_paths[1:]:
            path = policy.safe_path(name)
            if path.suffix != ".py" or not policy.matches(name, policy.source) or policy.is_protected(name):
                raise EngineeringError("V2 composition target exceeds approved artifact authority")
        if test.name != "test_" + source.name or self._ancestor(source, test):
            raise EngineeringError("V2 campaign test target must mirror source module identity")

    def _ancestor(self, source: PurePosixPath, test: PurePosixPath) -> bool:
        return source.is_relative_to(test) or test.is_relative_to(source)
