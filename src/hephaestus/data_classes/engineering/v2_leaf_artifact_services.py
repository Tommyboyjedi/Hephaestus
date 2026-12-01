from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.engineering.v2_design_compiler_port import V2DesignCompilerPort
from hephaestus.interfaces.engineering.v2_implementation_compiler_port import (
    V2ImplementationCompilerPort,
)
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.engineering.v2_symbol_catalog_port import V2SymbolCatalogPort
from hephaestus.interfaces.engineering.v2_test_compiler_port import V2TestCompilerPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.registry_port import RegistryPort


@dataclass(frozen=True)
class V2LeafArtifactServices:
    inventory: InventoryPort
    registry: RegistryPort
    reasoning: V2ReasoningPort
    design: V2DesignCompilerPort
    symbols: V2SymbolCatalogPort
    tests: V2TestCompilerPort
    implementation: V2ImplementationCompilerPort
    writer: V2ArtifactWriterPort
