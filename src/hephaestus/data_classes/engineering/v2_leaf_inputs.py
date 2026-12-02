from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.v2_pi_settings import V2PiSettings
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.interfaces.engineering.v2_pi_transport_port import V2PiTransportPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2LeafInputs:
    transport: Callable[[V2Commission], str]
    verifier: Verifier
    pi: V2PiTransportPort | None = None
    pi_settings: V2PiSettings | None = None
    verification_jobs_root: Path | None = None
