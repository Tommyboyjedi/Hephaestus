from dataclasses import replace

import pytest

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_step import BehaviourStep
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.role_authority import RoleAuthority


class TestDecomposition:
    @pytest.mark.parametrize("kind", ["outside", "missing", "duplicate", "too_many", "no_acceptance"])
    def test_invalid_behaviour_steps_rejected(self, kind: str) -> None:
        paths = ("src/demo/services/a.py", "src/demo/services/b.py")
        first = BehaviourStep("first", (paths[0],), ("a works",))
        second = BehaviourStep("second", (paths[1],), ("b works",))
        cases = {"outside": (first, replace(second, source_paths=("src/other.py",))),
                 "missing": (first,), "duplicate": (first, replace(second, description="first")),
                 "too_many": tuple(BehaviourStep(str(i), paths, ("works",)) for i in range(7)),
                 "no_acceptance": (first, replace(second, acceptance=()))}
        plan = ArchitectPlan("design", (), paths, ("invariant",), ("both work",), steps=cases[kind])
        policy = Policy(("src/*",), ("tests/*",), (), (("true",),), ("true",), (1,), (), 3, 10)
        with pytest.raises(EngineeringError, match="[Bb]ehaviour"):
            RoleAuthority().approved_scope(plan, policy)
