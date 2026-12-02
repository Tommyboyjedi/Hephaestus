from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.engineering.v2_import_normalizer_port import V2ImportNormalizerPort
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.engineering.v2_symbol_catalog_port import V2SymbolCatalogPort
from hephaestus.interfaces.engineering.v2_test_compiler_port import V2TestCompilerPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


@dataclass(frozen=True)
class V2PackageTestServices:
    inventory: InventoryPort
    reasoning: V2ReasoningPort
    symbols: V2SymbolCatalogPort
    compiler: V2TestCompilerPort
    writer: V2ArtifactWriterPort
    normalizer: V2ImportNormalizerPort
