import pytest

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

    def test_leading_document_title_retained_but_not_mandatory(self) -> None:
        task = "# Add value\r\n\r\nSet value to 2.\n## Do not change existing tests\n"
        assert BehaviourTraceability().index(task) == (
            RequestSpan("REQ-001", "# Add value\r\n", False),
            RequestSpan("REQ-003", "Set value to 2.\n"),
            RequestSpan("REQ-004", "## Do not change existing tests\n"),
        )

    @pytest.mark.parametrize("task", [
        "# Only requirement",
        "# Only requirement\n\n",
        "# Heading\nRequirement",
        "## Section\n\nRequirement",
        "    # Code comment\n\nRequirement",
        "```python\n# Code comment\n\nRequirement\n```",
        "Requirement\n\n# Additional requirement\n\nMore detail",
        "\n# Heading\n\nRequirement",
        "# \n\nRequirement",
    ])
    def test_other_heading_like_content_retains_mandatory_coverage(self, task: str) -> None:
        spans = BehaviourTraceability().index(task)
        assert spans and all(span.coverage_required for span in spans)
