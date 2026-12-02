from enum import StrEnum


class V2ArtifactKind(StrEnum):
    REGISTRY = "registry"
    TEST = "test"
    SOURCE = "source"
    COMPOSITION = "composition"
