from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.verification.v2_test_run import V2TestRun


class V2PytestReportPort(Protocol):
    def read(self, report: Path, code: int) -> V2TestRun: ...
