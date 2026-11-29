from src.formatting import Report, UpperFormatter


class TestFormatting:
    def test_existing_upper_formatter(self) -> None:
        assert Report(UpperFormatter()).render("Hello") == "HELLO"
