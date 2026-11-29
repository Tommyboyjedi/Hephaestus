import ast

from hephaestus.factories.composition import Composition


class TestFrameworkSyntax:
    def test_pytest_fixture_arity_is_same_for_self_and_targets(self) -> None:
        tree = ast.parse("class TestExample:\n    def test_it(self, a: int, b: int, c: int) -> None: pass")
        syntax = Composition().syntax()
        assert syntax.inspect(tree, "test") == ()
        assert any("ENG-004" in item for item in syntax.inspect(tree))

    def test_test_helpers_still_obey_arity(self) -> None:
        tree = ast.parse("class TestExample:\n    def helper(self, a: int, b: int, c: int) -> None: pass")
        assert any("ENG-004" in item for item in Composition().syntax().inspect(tree, "test"))

    def test_test_methods_still_require_types(self) -> None:
        tree = ast.parse("class TestExample:\n    def test_it(self, value): pass")
        assert any("ENG-005" in item for item in Composition().syntax().inspect(tree, "test"))
