from src.demo.interfaces.formatter import Formatter


class Report:
    def __init__(self, formatter: Formatter) -> None:
        self._formatter = formatter

    def render(self, value: str) -> str:
        return self._formatter.format(value)
