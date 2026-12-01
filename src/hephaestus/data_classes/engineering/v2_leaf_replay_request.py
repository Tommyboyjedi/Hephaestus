from dataclasses import dataclass, field

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent


@dataclass(frozen=True)
class V2LeafReplayRequest:
    behaviour_id: str
    baseline_manifest: str
    events: tuple[V2GateEvent, ...] = ()
    policy: V2RecoveryPolicy = field(default_factory=V2RecoveryPolicy)
