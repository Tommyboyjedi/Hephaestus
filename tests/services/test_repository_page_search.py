import json
from dataclasses import replace
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex


class TestRepositoryPageSearch:
    def test_search_retrieves_later_matching_page_without_sequential_reads(self, tmp_path: Path) -> None:
        (tmp_path / "long.txt").write_text("a" * 8000 + "UniquePaymentBehaviour")
        limits = replace(EngineeringLimits(), context_initial_pages=1)
        builder = RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))
        initial = builder.collect(tmp_path, "long")
        assert initial.delivered == (("long.txt", 0),)
        result = builder.expand(initial, ContextRequest(search="UniquePaymentBehaviour"))
        assert result.delivered == (("long.txt", 0), ("long.txt", 8000))
        assert result.requests == 1
        assert "UniquePaymentBehaviour" in result.text
        records = [json.loads(line) for line in result.text.splitlines() if line]
        assert records[-1]["offset"] == 8000
        assert records[-1]["content"] == "UniquePaymentBehaviour"

    def test_search_returns_only_new_matching_pages(self, tmp_path: Path) -> None:
        (tmp_path / "alpha.txt").write_text("alpha")
        (tmp_path / "beta.txt").write_text("beta")
        limits = replace(EngineeringLimits(), context_initial_pages=1)
        builder = RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))
        initial = builder.collect(tmp_path, "alpha")
        result = builder.expand(initial, ContextRequest(search="beta"))
        assert result.delivered == (("alpha.txt", 0), ("beta.txt", 0))
        after = builder.expand(result, ContextRequest(search="unknown"))
        assert after.delivered == result.delivered
        assert '"new_page_matches": 0' in after.text
