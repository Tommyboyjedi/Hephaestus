from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace

from hephaestus.data_classes.reports.file_change import FileChange


@dataclass(frozen=True)
class FileProposal:
    description: str
    files: tuple[FileChange, ...]
    kind: str
    trace: tuple[BehaviourTrace, ...] = ()
