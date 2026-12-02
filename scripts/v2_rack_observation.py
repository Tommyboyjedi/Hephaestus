from datetime import datetime
from typing import NamedTuple


class V2RackObservation(NamedTuple):
    invocation_id: str
    started: datetime
    finished: datetime
    service: str
    model: str
    state: str
    offered_tools: int | None
    prompt_tokens: int | None
    completion_tokens: int | None
    reasoning_tokens: int | None
    generation_seconds: float | None
