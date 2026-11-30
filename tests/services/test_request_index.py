from hephaestus.data_classes.reports.request_span import RequestSpan
from hephaestus.services.behaviour_traceability import BehaviourTraceability


class TestRequestIndex:
    def test_preserves_exact_unicode_line_endings_and_repeated_lines(self) -> None:
        task = "  Äß\r\n\r\nRepeat\n \t\nRepeat\nlast"
        spans = BehaviourTraceability().index(task)
        assert spans == (RequestSpan("REQ-001", "  Äß\r\n"), RequestSpan("REQ-003", "Repeat\n"),
                         RequestSpan("REQ-005", "Repeat\n"), RequestSpan("REQ-006", "last"))
        assert all(span.text in task for span in spans)
        assert BehaviourTraceability().index(task) == spans

    def test_no_nonblank_request(self) -> None:
        assert BehaviourTraceability().index(" \n\t") == ()
