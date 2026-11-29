from dataclasses import dataclass

from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.enums.role import Role


@dataclass(frozen=True)
class MigrationProposal:
    role: Role
    proposal: FileProposal
    scope: tuple[str, ...]
