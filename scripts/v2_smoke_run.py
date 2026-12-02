from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from v2_smoke_call import V2SmokeCall


class V2SmokeRun(NamedTuple):
    root: Path
    revision: str
    baseline: str
    task_sha256: str
    policy_sha256: str
    runtime_sha256: str
    started: datetime
    finished: datetime
    elapsed: float
    status: str
    diagnostic: str
    accepted: bool
    rollback_verified: bool | None
    behaviours: tuple[str, ...]
    calls: tuple[V2SmokeCall, ...]
