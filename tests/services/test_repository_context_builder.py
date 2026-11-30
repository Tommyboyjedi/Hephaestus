import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex


class TestRepositoryContextBuilder:
    def _builder(self, limits: EngineeringLimits) -> RepositoryContextBuilder:
        return RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex()))

    @pytest.mark.parametrize("count", [2, 200])
    def test_same_index_and_retrieval_for_all_repository_sizes(self, tmp_path: Path, count: int) -> None:
        for index in range(count):
            (tmp_path / f"file_{index:03}.py").write_text("class Other: pass")
        (tmp_path / "payment.py").write_text("class PaymentProcessor: pass")
        builder = self._builder(replace(EngineeringLimits(), context_initial_pages=1,
                                       context_search_results=1))
        context = builder.collect(tmp_path, "PaymentProcessor")
        assert len(context.entries) == count + 1
        assert context.delivered == (("payment.py", 0),)
        assert "PaymentProcessor" in context.text
        other = builder.expand(context, ContextRequest(search="file_000"))
        assert "file_000.py" in other.catalogued
        result = builder.expand(other, ContextRequest(path="file_000.py"))
        assert result.requests == 2 and result.delivered[-1] == ("file_000.py", 0)
        with pytest.raises(EngineeringError, match="Repeated"):
            builder.expand(result, ContextRequest(path="file_000.py"))

    def test_unicode_pages_are_exact_and_nonoverlapping(self, tmp_path: Path) -> None:
        (tmp_path / "text.txt").write_text("éabcdefg")
        builder = self._builder(replace(EngineeringLimits(), context_page_chars=4))
        first = builder.collect(tmp_path, "")
        second = builder.expand(first, ContextRequest(path="text.txt", offset=4))
        records = [json.loads(line) for line in second.text.splitlines() if line]
        pages = [record["content"] for record in records if "content" in record]
        assert pages == ["éabc", "defg"]
        assert records[-1]["next_offset"] is None
        with pytest.raises(EngineeringError, match="unaligned"):
            builder.expand(second, ContextRequest(path="text.txt", offset=2))

    def test_search_budget_and_repeat_are_mechanically_enforced(self, tmp_path: Path) -> None:
        (tmp_path / "a.py").write_text("class A: pass")
        builder = self._builder(replace(EngineeringLimits(), context_requests=1))
        context = builder.collect(tmp_path, "")
        context = builder.expand(context, ContextRequest(search="missing"))
        with pytest.raises(EngineeringError, match="budget"):
            builder.expand(context, ContextRequest(search="another"))
        builder = self._builder(EngineeringLimits())
        context = builder.expand(builder.collect(tmp_path, ""), ContextRequest(search="missing"))
        with pytest.raises(EngineeringError, match="Repeated"):
            builder.expand(context, ContextRequest(search=" MISSING "))

    @pytest.mark.parametrize("path", ["../outside.py", "/etc/passwd", "binary", "nul"])
    def test_nonmanifest_and_binary_requests_rejected(self, tmp_path: Path, path: str) -> None:
        (tmp_path / "binary").write_bytes(b"\xff")
        (tmp_path / "nul").write_bytes(b"\x00")
        builder = self._builder(EngineeringLimits())
        context = builder.collect(tmp_path, "")
        with pytest.raises(EngineeringError, match="Unknown, nontext"):
            builder.expand(context, ContextRequest(path=path))

    def test_changed_page_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "a.py"
        path.write_text("before")
        builder = self._builder(replace(EngineeringLimits(), context_initial_pages=0))
        context = builder.collect(tmp_path, "")
        path.write_text("after")
        with pytest.raises(EngineeringError, match="changed after indexing"):
            builder.expand(context, ContextRequest(path="a.py"))

    def test_byte_budget_blocks_instead_of_truncating(self, tmp_path: Path) -> None:
        (tmp_path / "a.txt").write_text("x" * 1000)
        builder = self._builder(replace(EngineeringLimits(), repository_context_bytes=500))
        context = builder.collect(tmp_path, "")
        assert context.delivered == ()
        with pytest.raises(EngineeringError, match="byte budget"):
            builder.expand(context, ContextRequest(path="a.txt"))

    def test_symlink_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "a.py"
        path.write_text("test")
        (tmp_path / "b.py").symlink_to(path)
        with pytest.raises(EngineeringError, match="Nonregular"):
            self._builder(EngineeringLimits()).collect(tmp_path, "")
