from collections.abc import Callable
from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2LeafInputs:
    transport: Callable[[V2Commission], str]
    verifier: Verifier
