from __future__ import annotations

import ast
import json
from pathlib import Path

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.consumer_site import ConsumerSite
from hephaestus.data_classes.architecture.module_source import ModuleSource
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.source_index import SourceIndex
from hephaestus.data_classes.architecture.value_exception import ValueException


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
