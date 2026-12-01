import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort


class ArtifactRecovery:
    def __init__(self, team: TeamPort, checkpoints: CheckpointPort) -> None:
        self.team = team
        self.checkpoints = checkpoints

    def correct(self, role: RoleRequest, rejection: tuple[RoleFailure, Checkpoint]) -> RoleRequest | BehaviourSubdivision:
        failure, checkpoint = rejection
        role.journal.record("role-failure", json.dumps(asdict(failure)))
        self.checkpoints.restore(role.root, checkpoint)
        if role.workspace.current_manifest() != checkpoint.manifest:
            raise EngineeringError("Focused preparation checkpoint was not restored")
        if failure.correction >= role.policy.limits.report_corrections:
            if role.evidence.test_dispute is not None:
                raise EngineeringError("Disputed test correction exhausted: " + failure.diagnostic)
            if failure.kind in (FailureKind.MECHANICAL, FailureKind.DESIGN_ARTIFACT, FailureKind.TEST_ARTIFACT):
                raise EngineeringError("Artifact correction exhausted: " + failure.diagnostic)
            return self.team.subdivide(role, failure)
        return replace(role, evidence=replace(role.evidence, prior_rejections=failure.correction + 1,
                                             report_correction=failure.diagnostic))
