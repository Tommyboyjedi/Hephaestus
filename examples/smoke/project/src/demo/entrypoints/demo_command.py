from src.demo.interfaces.report_factory_port import ReportFactoryPort
from src.demo.interfaces.report_port import ReportPort


class DemoCommand:
    def __init__(self, factory: ReportFactoryPort) -> None:
        self.factory = factory

    def run(self, value: str) -> str:
        report: ReportPort = self.factory.create()
        return report.render(value)
