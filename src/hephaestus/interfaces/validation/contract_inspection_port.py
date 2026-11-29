import ast
from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.architecture.class_index import ClassIndex
from hephaestus.data_classes.architecture.contract import Contract


class ContractInspectionPort(Protocol):
    def classes(self, root: Path, name: str) -> ClassIndex: ...
    def protocol(self, node: ast.ClassDef) -> bool: ...
    def check(self, root: Path, contract: Contract) -> None: ...
