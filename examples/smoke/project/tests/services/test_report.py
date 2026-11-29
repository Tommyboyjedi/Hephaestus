from src.demo.factories.demo_factory import DemoFactory
from src.demo.services.report import Report
from src.demo.services.upper_formatter import UpperFormatter


class TestReport:
    def test_existing_upper_formatter(self) -> None:
        assert Report(UpperFormatter()).render("Hello") == "HELLO"

    def test_composed_application(self) -> None:
        assert DemoFactory.main("Hello") == "HELLO"
