import ast
from typing import Protocol


class SyntaxPort(Protocol):
    def inspect(self, tree: ast.AST) -> tuple[str, ...]: ...
    def inspect_layout(self, tree: ast.AST) -> tuple[str, ...]: ...
