from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace


@dataclass(frozen=True)
class TraceCorrection:
    trace_additions: tuple[BehaviourTrace, ...]
