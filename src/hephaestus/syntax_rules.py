"""Small stateless AST measurements shared by both compliance gates."""

import ast

MAX_CLASS_LINES = 100
MAX_PARAMETERS = 2
MAX_BRANCHES = 3


def signature_issues(node: ast.FunctionDef | ast.AsyncFunctionDef, method: bool) -> list[str]:
    args = node.args
    positional = [*args.posonlyargs, *args.args]
    if method and positional and positional[0].arg in ("self", "cls"):
        positional = positional[1:]
    substantive = [*positional, *args.kwonlyargs]
    errors: list[str] = []
    if len(substantive) > MAX_PARAMETERS or args.vararg or args.kwarg:
        errors.append("ENG-004 Too many substantive parameters (limit: two substantive parameters)")
    if node.returns is None or any(arg.annotation is None for arg in substantive):
        errors.append("ENG-005 Missing type annotation")
    annotations = [arg.annotation for arg in substantive if arg.annotation is not None]
    if node.returns is not None:
        annotations.append(node.returns)
    if any(isinstance(item, ast.Name) and item.id == "Any" or
           isinstance(item, ast.Attribute) and item.attr == "Any"
           for annotation in annotations for item in ast.walk(annotation)):
        errors.append("ENG-005 Any is not an application contract")
    return errors


def class_span(node: ast.ClassDef) -> int:
    return (node.end_lineno or node.lineno) - node.lineno + 1


def if_arms(node: ast.If) -> int:
    arms = 1
    while node.orelse:
        # An actual elif has the same indentation as the preceding if.
        if (len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)
                and node.orelse[0].col_offset == node.col_offset):
            node = node.orelse[0]
            arms += 1
        else:
            return arms + 1
    return arms


def syntax_issues(tree: ast.AST) -> list[str]:
    errors: list[str] = []
    methods = {id(child) for node in ast.walk(tree) if isinstance(node, ast.ClassDef)
               for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            errors.extend(f"line {node.lineno}: {node.name}: {issue}"
                          for issue in signature_issues(node, id(node) in methods))
        elif isinstance(node, ast.ClassDef) and class_span(node) > MAX_CLASS_LINES:
            errors.append(f"ENG-002 line {node.lineno}: Class exceeds 100 lines: {node.name} (100 physical lines maximum)")
        elif isinstance(node, (ast.If, ast.Match)):
            arms = if_arms(node) if isinstance(node, ast.If) else len(node.cases)
            if arms > MAX_BRANCHES:
                errors.append(f"ENG-006 line {node.lineno}: {arms} conditional branches (limit 3)")
    return errors
