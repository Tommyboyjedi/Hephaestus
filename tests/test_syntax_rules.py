import ast

import pytest

from hephaestus.syntax_rules import syntax_issues


@pytest.mark.parametrize(("size", "accepted"), [(100, True), (101, False)])
def test_class_limit_excludes_decorator(size: int, accepted: bool) -> None:
    code = "@decorator\nclass A:\n" + "    x: int = 0\n" * (size - 1)
    assert (not syntax_issues(ast.parse(code))) is accepted


@pytest.mark.parametrize(("signature", "accepted"), [
    ("self, x: int, *, y: int = 0", True),
    ("self, x: int, *, y: int = 0, z: int = 0", False),
    ("self, *args: int", False),
    ("self, **kwargs: int", False),
    ("self, x", False),
    ("self, x: Any", False),
])
def test_method_parameter_and_type_rules(signature: str, accepted: bool) -> None:
    code = f"class A:\n    def run({signature}) -> None: pass"
    assert (not syntax_issues(ast.parse(code))) is accepted


def test_nested_else_if_is_separate_conditional() -> None:
    code = "if a:\n    pass\nelif b:\n    pass\nelse:\n    if c:\n        pass\n    else:\n        pass"
    assert not syntax_issues(ast.parse(code))


def test_three_arm_match_is_valid() -> None:
    assert not syntax_issues(ast.parse("match x:\n    case 1: pass\n    case 2: pass\n    case _: pass"))


def test_standalone_self_is_not_an_implicit_receiver() -> None:
    assert any("ENG-004" in issue for issue in syntax_issues(
        ast.parse("def f(self: int, a: int, b: int) -> None: pass")))
