"""Shared structural gate for production and newly proposed test code."""

import ast
from typing import Protocol

from .configuration import EngineeringLimits


class SyntaxPort(Protocol):
    def inspect(self, tree: ast.AST) -> tuple[str, ...]: ...


class SyntaxInspector:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def inspect(self, tree: ast.AST) -> tuple[str, ...]:
        errors: list[str] = []
        methods = {id(child) for node in ast.walk(tree) if isinstance(node, ast.ClassDef)
                   for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                errors.extend(self._signature(node, id(node) in methods))
                if id(node) not in methods:
                    errors.append("ENG-001 Unapproved standalone function: " + node.name)
            elif isinstance(node, ast.ClassDef):
                if (node.end_lineno or node.lineno) - node.lineno + 1 > self.limits.class_lines:
                    errors.append("ENG-002 Class exceeds 100 lines: " + node.name +
                                  " (100 physical lines maximum)")
            elif isinstance(node, (ast.If, ast.Match)):
                arms = self._arms(node) if isinstance(node, ast.If) else len(node.cases)
                if arms > self.limits.branches:
                    errors.append(f"ENG-006 {arms} conditional branches (limit 3)")
        if isinstance(tree, ast.Module):
            errors.extend(self._module_values(tree))
        return tuple(errors)

    def _module_values(self, tree: ast.Module) -> tuple[str, ...]:
        errors: list[str] = []
        pending = list(tree.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                errors.append(f"ENG-008 module-level variable at line {node.lineno}")
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            pending.extend(child for child in ast.iter_child_nodes(node)
                           if isinstance(child, ast.stmt))
        return tuple(errors)

    def _signature(self, node: ast.FunctionDef | ast.AsyncFunctionDef,
                   method: bool) -> tuple[str, ...]:
        args = node.args
        positional = [*args.posonlyargs, *args.args]
        if method and positional and positional[0].arg in ("self", "cls"):
            positional = positional[1:]
        substantive = [*positional, *args.kwonlyargs]
        errors: list[str] = []
        if len(substantive) > self.limits.parameters or args.vararg or args.kwarg:
            errors.append("ENG-004 Too many substantive parameters (limit: two substantive parameters)")
        if node.returns is None or any(arg.annotation is None for arg in substantive):
            errors.append("ENG-005 Missing type annotation")
        annotations = [arg.annotation for arg in substantive if arg.annotation is not None]
        if node.returns is not None:
            annotations.append(node.returns)
        forbidden = {"Any", "dict", "Dict", "Mapping", "MutableMapping", "TypedDict"}
        for annotation in annotations:
            if any((isinstance(item, ast.Name) and item.id in forbidden) or
                   (isinstance(item, ast.Attribute) and item.attr in forbidden) or
                   (isinstance(item, ast.Constant) and isinstance(item.value, str)
                    and any(word in item.value.replace("[", " ").replace("]", " ").split()
                            for word in forbidden))
                   for item in ast.walk(annotation)):
                errors.append("ENG-005 Dictionary or Any is not an application contract")
        for item in ast.walk(node):
            if isinstance(item, ast.Return) and isinstance(item.value, (ast.Dict, ast.DictComp)):
                errors.append("ENG-005 Dictionary returned across a method boundary")
        return tuple(f"{node.name}: {error}" for error in errors)

    def _arms(self, node: ast.If) -> int:
        arms = 1
        while node.orelse:
            if (len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)
                    and node.orelse[0].col_offset == node.col_offset):
                node = node.orelse[0]
                arms += 1
            else:
                return arms + 1
        return arms
