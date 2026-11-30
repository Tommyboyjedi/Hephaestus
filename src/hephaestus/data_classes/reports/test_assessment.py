from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace


@dataclass(frozen=True)
class TestAssessment:
    verdict: str
    findings: tuple[str, ...]
    evidence: str
    trace: tuple[BehaviourTrace, ...] = ()
