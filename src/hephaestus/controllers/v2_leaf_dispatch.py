from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_leaf_artifact_stages_port import V2LeafArtifactStagesPort
from hephaestus.interfaces.engineering.v2_leaf_gate_stages_port import V2LeafGateStagesPort


class V2LeafDispatch:
    def __init__(self, artifacts: V2LeafArtifactStagesPort, gates: V2LeafGateStagesPort) -> None:
        self.artifacts = artifacts
        self.gates = gates

    def baseline(self, request: V2LeafRequest) -> V2TestRun:
        return self.gates.baseline(request)

    def execute(self, context: V2LeafContext) -> V2LeafStep:
        state, phase = context.state, context.state.phase
        if phase in (V2LeafPhase.ORACLE, V2LeafPhase.RECHECK_ORACLE):
            if state.observed_tests in state.vetoed_tests:
                raise EngineeringError("V2 unchanged vetoed test cannot be recommissioned")
            return self.gates.oracle(context)
        if phase in (V2LeafPhase.GREEN, V2LeafPhase.RECHECK_GREEN) and state.candidate in state.rejected_implementations:
            raise EngineeringError("V2 rejected implementation cannot be reverified unchanged")
        if phase in (V2LeafPhase.RED, V2LeafPhase.RECHECK_RED, V2LeafPhase.GREEN, V2LeafPhase.RECHECK_GREEN):
            return self.gates.verify(context)
        if phase == V2LeafPhase.DESIGN:
            return self.artifacts.design(context)
        if phase == V2LeafPhase.TEST_RENDER:
            return self.artifacts.tests(context)
        if phase == V2LeafPhase.IMPLEMENTATION:
            return self.artifacts.implementation(context)
        if phase == V2LeafPhase.TEST_COMPLIANCE:
            return self.gates.test_compliance(context)
        if phase == V2LeafPhase.SOURCE_COMPLIANCE:
            return self.gates.source_compliance(context)
        if phase == V2LeafPhase.FINAL_REVIEW:
            return self.gates.final_review(context)
        raise EngineeringError("Unexpected V2 dispatch phase")
