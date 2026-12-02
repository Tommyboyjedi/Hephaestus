from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic


@dataclass(frozen=True)
class V2ImplementationDecision:
    methods: tuple[V2MethodLogic, ...]
