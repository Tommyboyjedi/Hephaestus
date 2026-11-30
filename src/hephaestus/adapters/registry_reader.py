from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.consumer_site import ConsumerSite
from hephaestus.data_classes.architecture.module_source import ModuleSource
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.source_index import SourceIndex
from hephaestus.data_classes.architecture.value_exception import ValueException


class RegistryReader:
    def load(self, root: Path) -> Registry:
        path = root / "architecture.json"
        return self.decode(path.read_text()) if path.is_file() else Registry((), ())

    def decode(self, text: str) -> Registry:
        raw = json.loads(text)
        if not isinstance(raw, dict) or set(raw) - {"bindings", "exceptions", "function_exceptions"}:
            raise ValueError("Invalid architecture registry schema")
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
        return SourceIndex(tuple(ModuleSource(name, ast.parse((root / path).read_text()), path)
                                 for path, name in self.module_names(root, ())))

    def module_names(self, root: Path, planned: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
        paths = {path.relative_to(root) for path in self._paths(root)}
        paths.update(Path(name) for name in planned if name.endswith(".py"))
        paths = {path for path in paths if path.parts[0] not in ("tests", "scripts", "examples")}
        roots = {self._package(path) for path in paths
                 if path.as_posix() not in ("src/__init__.py", "__init__.py")}
        multiple = len(roots) > 1
        modules = []
        for relative in sorted(paths):
            package = self._package(relative)
            name = ".".join(relative.relative_to(package).with_suffix("").parts)
            if multiple or relative.as_posix() == "src/__init__.py":
                name = package.name + "." + name
            modules.append((relative.as_posix(), name))
        return tuple(modules)

    def _paths(self, root: Path) -> tuple[Path, ...]:
        if (root / ".git").exists():
            tracked = subprocess.check_output(
                ["git", "-C", str(root), "ls-files", "-z", "--", "*.py"], text=True)
            return tuple(root / name for name in sorted(tracked.split("\x00")) if name)
        return tuple(sorted(root.rglob("*.py")))

    def _package(self, path: Path) -> Path:
        parts = path.parts
        if parts[0] == "src" and len(parts) > 2:
            return Path(*parts[:2])
        return Path(parts[0]) if len(parts) > 1 else Path(".")
