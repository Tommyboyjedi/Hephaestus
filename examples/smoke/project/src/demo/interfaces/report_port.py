from typing import Protocol


class ReportPort(Protocol):
    def render(self, value: str) -> str: ...
