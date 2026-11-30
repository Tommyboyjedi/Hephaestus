import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.repository_context_builder import RepositoryContextBuilder


class TestRepositoryContextBuilder:
    def test_complete_ordered_text_snapshot(self, tmp_path: Path) -> None:
        (tmp_path / "b.py").write_text("class B: pass")
        (tmp_path / "a.md").write_text("é")
        context = RepositoryContextBuilder(EngineeringLimits(), FileInventory()).collect(tmp_path)
        assert context.complete
        assert json.loads(context.text) == [
            {"path": "a.md", "content": "é"}, {"path": "b.py", "content": "class B: pass"}]

    @pytest.mark.parametrize("kind", ["file_count", "size", "encoded_size", "binary", "nul"])
    def test_incomplete_never_returns_partial_evidence(self, tmp_path: Path, kind: str) -> None:
        limits = EngineeringLimits()
        if kind == "file_count":
            limits = replace(limits, repository_context_files=0)
        elif kind == "size":
            limits = replace(limits, repository_context_bytes=1)
        elif kind == "encoded_size":
            limits = replace(limits, repository_context_bytes=4)
        content = {"binary": b"\xff", "nul": b"\x00"}.get(kind, b"abc")
        (tmp_path / "a.py").write_bytes(content)
        context = RepositoryContextBuilder(limits, FileInventory()).collect(tmp_path)
        assert not context.complete and context.text == ""

    def test_symlink_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "a.py"
        path.write_text("test")
        (tmp_path / "b.py").symlink_to(path)
        with pytest.raises(EngineeringError, match="Nonregular"):
            RepositoryContextBuilder(EngineeringLimits(), FileInventory()).collect(tmp_path)
