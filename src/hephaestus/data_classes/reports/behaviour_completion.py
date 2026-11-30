from dataclasses import dataclass

from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence


@dataclass(frozen=True)
class BehaviourCompletion:
    behaviour_id: str
    manifest: str
    architecture: ArchitectPlan | None
    test_selectors: tuple[str, ...]
    red_gate: RedGateEvidence | None
    test_trace: tuple[BehaviourTrace, ...]
    developer_trace: tuple[BehaviourTrace, ...]
    verification_codes: tuple[int, ...]
    green_assessment: RedAssessment | None = None
