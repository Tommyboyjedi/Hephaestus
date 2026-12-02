from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.engineering.v2_behaviour_tests import V2BehaviourTests
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.verification.v2_test_run import V2TestRun


@dataclass(frozen=True)
class V2LeafContext:
    request: V2LeafRequest
    state: V2LeafState
    baseline_run: V2TestRun
    design: V2DesignArtifacts | None = None
    tests: V2RenderedTests | None = None
    latest_run: V2TestRun | None = None
    behaviour_tests: tuple[V2BehaviourTests, ...] = ()
    rejected_oracles: tuple[V2BehaviourTests, ...] = ()
    failed_sources: tuple[str, ...] = ()
