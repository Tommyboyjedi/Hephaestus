from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.services.v2_specification_builder import V2SpecificationBuilder


class TestV2RequirementClauses:
    def test_offsets_preserve_wrapped_text_and_qualified_names(self) -> None:
        task = ("# Task\r\n\r\nUse src.demo.formatter.Formatter and src/demo/formatter.py. "
                "Return Python str.lower() for empty strings,\r\nUnicode and ordinary input. "
                "Keep version 1.25, e.g. for existing clients; preserve old tests.")
        builder = V2SpecificationBuilder(EngineeringLimits())
        spans = builder.spans(task)
        assert tuple(item.text for item in spans) == (
            "# Task", "Use src.demo.formatter.Formatter and src/demo/formatter.py.",
            "Return Python str.lower() for empty strings,\r\nUnicode and ordinary input.",
            "Keep version 1.25, e.g. for existing clients;", "preserve old tests.")
        assert tuple(item.id for item in spans) == (
            "REQ-001.01", "REQ-002.01", "REQ-002.02", "REQ-002.03", "REQ-002.04")
        assert all(task[item.start:item.end] == item.text for item in spans)
        assert spans == builder.spans(task)

    def test_inline_quoted_punctuation_is_not_a_boundary(self) -> None:
        task = 'Return "Hello. World" for `value.strip(); value.lower()` inputs. Preserve tests.'
        spans = V2SpecificationBuilder(EngineeringLimits()).spans(task)
        assert tuple(item.text for item in spans) == (
            task.removesuffix(" Preserve tests."), "Preserve tests.")
        assert all(task[item.start:item.end] == item.text for item in spans)

    def test_no_arbitrary_clause_count_limit(self) -> None:
        task = " ".join(f"Preserve distinct requirement {index}." for index in range(125))
        spans = V2SpecificationBuilder(EngineeringLimits()).spans(task)
        assert len(spans) == 125
        assert len({item.id for item in spans}) == len(spans)
        assert all(task[item.start:item.end] == item.text for item in spans)
