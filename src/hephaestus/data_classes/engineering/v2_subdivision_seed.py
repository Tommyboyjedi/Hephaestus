from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.engineering.v2_behaviour_tests import V2BehaviourTests
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.verification.v2_test_run import V2TestRun


@dataclass(frozen=True)
class V2SubdivisionSeed:
    design: V2DesignArtifacts
    tests: V2RenderedTests
    groups: tuple[V2BehaviourTests, ...]
    frozen_manifest: str
    failed_sources: tuple[str, ...]
    last_failure: V2TestRun
