from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.validators.test_assertions import TestAssertions


class TestAssertionPreservation:
    def test_only_disputed_method_body_may_change(self) -> None:
        path = "tests/services/test_value.py"
        original = "class TestValue:\n    def test_a(self):\n        assert 1 == 2\n    def test_b(self):\n        assert 3 == 3\n"
        before = FileProposal("test", (FileChange(path, original),), "test")
        selector = (path + "::TestValue::test_a",)
        corrected = FileProposal("test", (FileChange(path, original.replace("1 == 2", "1 == 1")),), "test")
        assert TestAssertions().preserve_uncontested(before, (corrected, selector))
        altered = FileProposal("test", (FileChange(path, original.replace("3 == 3", "True")),), "test")
        assert not TestAssertions().preserve_uncontested(before, (altered, selector))
        removed = FileProposal("test", (FileChange(path, original.split("    def test_b")[0]),), "test")
        assert not TestAssertions().preserve_uncontested(before, (removed, selector))
