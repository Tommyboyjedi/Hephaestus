import ast

import pytest

from hephaestus.factories.composition import Composition


class TestDictionaryBoundaries:
    @pytest.mark.parametrize("source", [
        "from typing import Mapping as M\nclass A:\n    def run(self, data: M[str, int]) -> int: return 1",
        "class A:\n    def run(self) -> object:\n        value = {}\n        return value",
        "class A:\n    def run(self) -> object: return dict()",
        "from dataclasses import dataclass\n@dataclass(frozen=True)\nclass A:\n    value: dict[str, int]",
        "type Raw = dict[str, int]\nclass A:\n    def run(self, data: Raw) -> int: return 1",
        "from typing import TypedDict\nclass A(TypedDict):\n    value: int",
        "class A:\n    def run(self, data: 'dict[str,int]') -> int: return 1",
    ])
    def test_dictionary_aliases_and_indirect_returns(self, source: str) -> None:
        assert any("ENG-005" in issue for issue in Composition().syntax().inspect(ast.parse(source)))
