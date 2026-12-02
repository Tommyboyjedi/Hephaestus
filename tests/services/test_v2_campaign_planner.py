from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.v2_specification_fixture import V2SpecificationFixture
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2CampaignPlanner:
    def _request(self, tmp_path: Path) -> V2CampaignPlanRequest:
        tests = V2CompilerFixture().request(tmp_path)
        policy = tests.symbols.policy
        evidence = tmp_path / "specification"
        evidence.mkdir()
        composition = Composition()
        task = (Path(__file__).resolve().parents[2] / "examples/smoke/task.md").read_text()
        specification = composition.specify_v2(V2SpecificationRequest(
            task, composition.journal_factory(evidence)), V2SpecificationFixture().reply)
        target = V2WorkTarget(tests.symbols.approved_source_paths[0], tests.target)
        assignments = tuple(V2WorkAssignment(item.behaviour.id, "WP-001")
                            for item in specification.behaviours)
        return V2CampaignPlanRequest(specification, policy, (target,), assignments)

    def test_shared_class_is_one_package_with_separate_behaviours(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        plan = Composition().plan_v2_campaign(request)
        assert plan == Composition().plan_v2_campaign(request)
        assert len(plan.packages) == 1
        assert plan.packages[0].behaviours == request.specification.behaviours
        assert plan.packages[0].target == request.targets[0]
        assert plan.specification.constraints == request.specification.constraints
        assert plan.specification.task_digest == request.specification.task_digest

    def test_multiple_authorized_packages_preserve_order_and_grounding(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        second = V2WorkTarget("src/demo/services/other.py", "tests/services/test_other.py")
        policy = replace(request.policy, source=(*request.policy.source, second.source_path),
                         tests=(*request.policy.tests, second.test_path))
        assignments = (*request.assignments[:2], replace(request.assignments[2], target_id="WP-002"))
        plan = Composition().plan_v2_campaign(replace(
            request, policy=policy, targets=(*request.targets, second), assignments=assignments))
        assert tuple(item.id for item in plan.packages) == ("WP-001", "WP-002")
        assert plan.packages[0].behaviours == request.specification.behaviours[:2]
        assert plan.packages[1].behaviours == request.specification.behaviours[2:]

    @pytest.mark.parametrize("defect", ["missing", "duplicate", "foreign", "target", "overlap", "unused", "protected", "mirror"])
    def test_incomplete_or_unauthorized_plan_fails_closed(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        target = request.targets[0]
        extra = V2WorkTarget("src/demo/services/other.py", "tests/services/test_other.py")
        policy = replace(request.policy, source=(*request.policy.source, extra.source_path),
                         tests=(*request.policy.tests, extra.test_path))
        variants = {
            "missing": replace(request, assignments=request.assignments[:-1]),
            "duplicate": replace(request, assignments=(*request.assignments, request.assignments[0])),
            "foreign": replace(request, assignments=(*request.assignments[:2], V2WorkAssignment("BH-999", "WP-001"))),
            "target": replace(request, targets=(replace(target, source_path="../unauthorized.py"),)),
            "overlap": replace(request, targets=(target, target)),
            "unused": replace(request, targets=(target, extra), policy=policy),
            "protected": replace(request, policy=replace(request.policy, immutable=(target.source_path,))),
            "mirror": replace(request, policy=policy, targets=(replace(target, test_path=extra.test_path),)),
        }
        with pytest.raises(EngineeringError):
            Composition().plan_v2_campaign(variants[defect])

    def test_explicit_single_target_authority_maps_all_frozen_behaviours(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        plan = Composition().plan_v2_campaign(replace(
            request, assignments=(), all_behaviours_to_single_target=True))
        assert plan == Composition().plan_v2_campaign(request)
        assert len(plan.packages[0].behaviours) == 3

    @pytest.mark.parametrize("defect", ["not_approved", "mixed_authority", "multiple_targets"])
    def test_single_target_mode_does_not_infer_or_expand_authority(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        second = V2WorkTarget("src/demo/services/other.py", "tests/services/test_other.py")
        policy = replace(request.policy, source=(*request.policy.source, second.source_path),
                         tests=(*request.policy.tests, second.test_path))
        variants = {
            "not_approved": replace(request, assignments=()),
            "mixed_authority": replace(request, all_behaviours_to_single_target=True),
            "multiple_targets": replace(request, assignments=(), all_behaviours_to_single_target=True,
                                        targets=(*request.targets, second), policy=policy),
        }
        with pytest.raises(EngineeringError, match="assignment|single-target"):
            Composition().plan_v2_campaign(variants[defect])
