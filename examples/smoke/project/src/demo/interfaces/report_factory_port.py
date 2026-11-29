from typing import Protocol

from src.demo.interfaces.report_port import ReportPort


class ReportFactoryPort(Protocol):
    def create(self) -> ReportPort: ...
