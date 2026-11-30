from typing import Protocol

from hephaestus.data_classes.reports.file_proposal import FileProposal


class TestAssertionsPort(Protocol):
    def preserve(self, before: FileProposal, after: FileProposal) -> bool: ...
    def preserve_uncontested(self, before: FileProposal,
                            revision: tuple[FileProposal, tuple[str, ...]]) -> bool: ...
