from typing import Protocol


class CommandPort(Protocol):
    def run(self, value: str) -> str: ...
