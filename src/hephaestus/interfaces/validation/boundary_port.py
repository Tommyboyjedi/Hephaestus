import ast
from typing import Protocol


class BoundaryPort(Protocol):
    def inspect_boundaries(self, tree: ast.AST) -> tuple[str, ...]: ...
