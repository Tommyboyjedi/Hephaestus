import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class ClassIndex:
    entries: tuple[ast.ClassDef, ...]

    def get(self, name: str) -> ast.ClassDef | None:
        return next((node for node in self.entries if node.name == name), None)
