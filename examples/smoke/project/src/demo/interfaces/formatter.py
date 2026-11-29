from typing import Protocol


class Formatter(Protocol):
    def format(self, value: str) -> str: ...
