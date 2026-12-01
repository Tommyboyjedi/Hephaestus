from dataclasses import dataclass


@dataclass(frozen=True)
class V2SymbolDeclaration:
    """Controller-validated architectural declaration, not a model-assigned import."""

    path: str
    name: str
    methods: tuple[str, ...] = ()
