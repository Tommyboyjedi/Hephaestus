import ast
from typing import Protocol


class PackagePort(Protocol):
    def inspect(self, path: str, tree: ast.Module) -> tuple[str, ...]: ...
    def inspect_mirror(self, path: str, source_paths: tuple[str, ...]) -> tuple[str, ...]: ...
