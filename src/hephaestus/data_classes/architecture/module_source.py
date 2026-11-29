from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleSource:
    name: str
    tree: ast.Module
    path: str = ""
