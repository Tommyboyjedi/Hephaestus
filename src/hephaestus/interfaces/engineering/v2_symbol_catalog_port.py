from typing import Protocol

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest


class V2SymbolCatalogPort(Protocol):
    def build(self, request: V2SymbolRequest) -> tuple[V2Symbol, ...]: ...
