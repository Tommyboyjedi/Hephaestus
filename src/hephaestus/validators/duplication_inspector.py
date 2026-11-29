import ast
import re

from hephaestus.configuration.duplication_rules import DuplicationRules
from hephaestus.data_classes.architecture.duplicate_block import DuplicateBlock
from hephaestus.data_classes.architecture.source_index import SourceIndex


class DuplicationInspector:
    def __init__(self, rules: DuplicationRules) -> None:
        self.rules = rules

    def inspect(self, source: SourceIndex) -> tuple[str, ...]:
        seen: dict[str, str] = {}
        findings: list[str] = []
        for module in source.modules:
            for cls in module.tree.body:
                if not isinstance(cls, ast.ClassDef):
                    continue
                for method in cls.body:
                    if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    location = module.path + ":" + cls.name + "." + method.name
                    for block in self._blocks(method, location):
                        previous = seen.setdefault(block.fingerprint, block.location)
                        if previous != block.location:
                            findings.append("ENG-022 Duplicate implementation: "
                                            + previous + " and " + block.location)
        return tuple(sorted(set(findings)))

    def _blocks(self, method: ast.FunctionDef | ast.AsyncFunctionDef,
                location: str) -> tuple[DuplicateBlock, ...]:
        arguments = {*method.args.posonlyargs, *method.args.args, *method.args.kwonlyargs}
        local = {arg.arg for arg in arguments} | {
            node.id for node in ast.walk(method)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
        result = []
        for node in ast.walk(method):
            for _, value in ast.iter_fields(node):
                if not isinstance(value, list) or not value or not all(
                        isinstance(item, ast.stmt) for item in value):
                    continue
                statements = tuple(item for item in value if isinstance(item, ast.stmt))
                width = self.rules.minimum_statements
                windows = (statements[index:index + width]
                           for index in range(len(statements) - width + 1))
                for window in windows:
                    if sum(1 for item in window for _ in ast.walk(item)) < self.rules.minimum_nodes:
                        continue
                    fingerprint = self._fingerprint(window, frozenset(local))
                    span = str(window[0].lineno) + "-" + str(window[-1].end_lineno)
                    result.append(DuplicateBlock(fingerprint, location + ":" + span))
        return tuple(result)

    def _fingerprint(self, statements: tuple[ast.stmt, ...], local: frozenset[str]) -> str:
        # Keep external names, attributes, operators and literals; normalize local names.
        text = ast.dump(ast.Module(body=list(statements), type_ignores=[]), include_attributes=False)
        names: dict[str, str] = {}
        for match in re.finditer(r"Name\(id='([A-Za-z_]\w*)'", text):
            name = match.group(1)
            if name in local:
                names.setdefault(name, "$local" + str(len(names)))
        return re.sub(r"Name\(id='([A-Za-z_]\w*)'",
                      lambda match: "Name(id='" + names.get(match.group(1), match.group(1)) + "'", text)
