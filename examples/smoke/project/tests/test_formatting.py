from src.formatting import Report, UpperFormatter


def test_existing_upper_formatter() -> None:
    assert Report(UpperFormatter()).render("Hello") == "HELLO"
