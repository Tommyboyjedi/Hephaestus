from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_design_compiler_port import V2DesignCompilerPort
from hephaestus.interfaces.engineering.v2_implementation_compiler_port import (
    V2ImplementationCompilerPort,
)
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort


@dataclass(frozen=True)
class V2NormalizationRepairServices:
    design: V2DesignCompilerPort
    implementation: V2ImplementationCompilerPort
    reasoning: V2ReasoningPort
    syntax: SyntaxPort
