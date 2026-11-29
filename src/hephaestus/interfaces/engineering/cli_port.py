from typing import Protocol


class CliPort(Protocol):
    def run(self) -> int: ...
