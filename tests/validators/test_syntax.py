import ast

import pytest

from hephaestus.factories.composition import Composition


class TestSyntax:
    @pytest.mark.parametrize(("size", "accepted"), [(100, True), (101, False)])
    def test_class_limit_excludes_decorator(self, size: int, accepted: bool) -> None:
        code = "@decorator\nclass A:\n" + "    x: int = 0\n" * (size - 1)
        assert (not Composition().syntax().inspect(ast.parse(code))) is accepted

    @pytest.mark.parametrize(("signature", "accepted"), [
        ("self, x: int, *, y: int = 0", True),
        ("self, x: int, *, y: int = 0, z: int = 0", False),
        ("self, *args: int", False),
        ("self, **kwargs: int", False),
        ("self, x", False),
        ("self, x: Any", False),
    ])
    def test_method_parameter_and_type_rules(self, signature: str, accepted: bool) -> None:
        code = f"class A:\n    def run({signature}) -> None: pass"
        assert (not Composition().syntax().inspect(ast.parse(code))) is accepted

    def test_nested_else_if_is_separate_conditional(self) -> None:
        code = "if a:\n    pass\nelif b:\n    pass\nelse:\n    if c:\n        pass\n    else:\n        pass"
        assert not Composition().syntax().inspect(ast.parse(code))

    def test_three_arm_match_is_valid(self) -> None:
        assert not Composition().syntax().inspect(ast.parse("match x:\n    case 1: pass\n    case 2: pass\n    case _: pass"))

    def test_standalone_self_is_not_an_implicit_receiver(self) -> None:
        assert any("ENG-004" in issue for issue in Composition().syntax().inspect(
            ast.parse("def f(self: int, a: int, b: int) -> None: pass")))

    @pytest.mark.parametrize("source", [
        "MAX_DIFF_CHARS = 400000",
        "def helper() -> None: pass",
        "class Example:\n    def run(self, value: dict[str, str]) -> str: return ''",
        "class Example:\n    def run(self) -> dict[str, str]: return {}",
        "class Example:\n    def run(self) -> object: return {}",
    ])
    def test_forbidden_object_patterns(self, source: str) -> None:
        assert Composition().syntax().inspect(ast.parse(source))

    def test_internal_dictionary_is_permitted(self) -> None:
        source = "class Example:\n    def run(self) -> int:\n        values = {'x': 1}\n        return values['x']"
        assert not Composition().syntax().inspect(ast.parse(source))
