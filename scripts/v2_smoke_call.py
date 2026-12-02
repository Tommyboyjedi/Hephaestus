from datetime import datetime
from typing import NamedTuple


class V2SmokeCall(NamedTuple):
    number: int
    kind: str
    started: datetime
    finished: datetime
    elapsed: float
    status: str
    commission_sha256: str

    @property
    def role(self) -> str:
        roles = {"specification": "specificator", "subdivision": "specificator",
                 "design": "architect", "composition_design": "architect",
                 "tests": "tester", "implementation": "developer",
                 "source_refactor": "refactorer", "test_refactor": "test_refactorer",
                 "normalization_repair": "normalization_refactorer"}
        return roles.get(self.kind, "reviewer")
