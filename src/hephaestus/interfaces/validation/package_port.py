import ast
from typing import Protocol


class PackagePort(Protocol):
    def inspect(self, path: str, tree: ast.Module) -> tuple[str, ...]: ...
