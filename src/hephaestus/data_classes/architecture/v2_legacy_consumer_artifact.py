from dataclasses import dataclass

from hephaestus.data_classes.reports.file_change import FileChange


@dataclass(frozen=True)
class V2LegacyConsumerArtifact:
    change: FileChange
    receiver: str
