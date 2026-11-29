from typing import Protocol


class Formatter(Protocol):
    def format(self, value: str) -> str: ...


class UpperFormatter:
    def format(self, value: str) -> str:
        return value.upper()


class Report:
    def __init__(self, formatter: Formatter) -> None:
        self._formatter = formatter

    def render(self, value: str) -> str:
        return self._formatter.format(value)
