"""Typed architecture registry and parsed-source records."""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class ConsumerSite:
    module: str
    receiver: str


@dataclass(frozen=True)
class Binding:
    implementation: str
    port: str
    consumer_module: str
    receiver: str
    annotation_sites: tuple[str, ...]
    additional_consumers: tuple[ConsumerSite, ...] = ()


@dataclass(frozen=True)
class ValueException:
    name: str
    reason: str
    methods: tuple[str, ...]


@dataclass(frozen=True)
class Registry:
    bindings: tuple[Binding, ...]
    exceptions: tuple[ValueException, ...]


@dataclass(frozen=True)
class ModuleSource:
    name: str
    tree: ast.Module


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


class RegistryPort(Protocol):
    def load(self, root: Path) -> Registry: ...
    def index(self, root: Path) -> SourceIndex: ...


class RegistryReader:
    def load(self, root: Path) -> Registry:
        raw = json.loads((root / "architecture.json").read_text())
        if raw.get("function_exceptions"):
            raise ValueError("Standalone-function exceptions are no longer permitted")
        return Registry(
            tuple(Binding(item["implementation"], item["port"], item["consumer_module"],
                          item["receiver"], tuple(item["annotation_sites"]),
                          tuple(ConsumerSite(site["module"], site["receiver"])
                                for site in item.get("additional_consumers", ())))
                  for item in raw["bindings"]),
            tuple(ValueException(item["name"], item["reason"], tuple(item["methods"]))
                  for item in raw["exceptions"]),
        )

    def index(self, root: Path) -> SourceIndex:
        source = root / "src/hephaestus"
        return SourceIndex(tuple(ModuleSource(
            ".".join(path.relative_to(source).with_suffix("").parts), ast.parse(path.read_text()))
            for path in sorted(source.rglob("*.py"))))
