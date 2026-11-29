from __future__ import annotations

import ast
from dataclasses import dataclass

from hephaestus.data_classes.architecture.module_source import ModuleSource


@dataclass(frozen=True)
class SourceIndex:
    modules: tuple[ModuleSource, ...]

    def module(self, name: str) -> ast.Module | None:
        return next((item.tree for item in self.modules if item.name == name), None)

    def class_node(self, name: str) -> ast.ClassDef | None:
        module, _, symbol = name.rpartition(".")
        tree = self.module(module)
        if tree is None:
            return None
        return next((node for node in tree.body
                     if isinstance(node, ast.ClassDef) and node.name == symbol), None)

    def class_names(self) -> frozenset[str]:
        return frozenset(item.name + "." + node.name for item in self.modules
                         for node in item.tree.body if isinstance(node, ast.ClassDef))
