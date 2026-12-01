from dataclasses import dataclass

from hephaestus.data_classes.verification.red_gate_evidence import RedGateEvidence


@dataclass(frozen=True)
class OracleFacts:
    missing_approved_sources: tuple[str, ...]
    selected_test_source: tuple[tuple[str, str], ...]
    other_test_outcomes: tuple[tuple[str, str], ...]
    red_gate: RedGateEvidence
