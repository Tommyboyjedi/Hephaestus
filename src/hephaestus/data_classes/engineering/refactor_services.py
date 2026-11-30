from dataclasses import dataclass

from hephaestus.interfaces.engineering.refactor_candidate_port import RefactorCandidatePort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort


@dataclass(frozen=True)
class RefactorServices:
    candidate: RefactorCandidatePort
    checkpoints: CheckpointPort
