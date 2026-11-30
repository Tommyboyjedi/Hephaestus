from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.services.journal import Journal


class TestJournal:
    def test_verification_evidence_remains_chronological_past_three_digit_index(self, tmp_path: Path) -> None:
        journal = Journal(tmp_path, EngineeringLimits())
        journal.index = 997
        for index in range(4):
            journal.record("verification", str(index))
        assert journal.verification_logs(2) == ("2", "3")
