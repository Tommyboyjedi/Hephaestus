import ast
from typing import Protocol


class PackageDependencyPort(Protocol):
    def inspect(self, path: str, tree: ast.Module) -> tuple[str, ...]: ...
