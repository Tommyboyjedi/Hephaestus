from src.demo.entrypoints.demo_command import DemoCommand
from src.demo.interfaces.command_port import CommandPort
from src.demo.interfaces.report_port import ReportPort
from src.demo.services.report import Report
from src.demo.services.upper_formatter import UpperFormatter


class DemoFactory:
    def create(self) -> ReportPort:
        return Report(UpperFormatter())

    @staticmethod
    def main(value: str) -> str:
        command: CommandPort = DemoCommand(DemoFactory())
        return command.run(value)
