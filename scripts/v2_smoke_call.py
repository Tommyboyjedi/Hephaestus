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
