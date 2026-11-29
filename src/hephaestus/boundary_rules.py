"""Static detection of dictionary-based boundary declarations and obvious return paths."""

import ast
from typing import Protocol


class BoundaryPort(Protocol):
    def inspect_boundaries(self, tree: ast.AST) -> tuple[str, ...]: ...


class BoundaryInspector:
    def inspect_boundaries(self, tree: ast.AST) -> tuple[str, ...]:
        forbidden = self._forbidden(tree)
        errors: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                errors.extend(self._method(node, forbidden))
            elif isinstance(node, ast.ClassDef):
                errors.extend(self._record(node, forbidden))
        return tuple(errors)

    def _forbidden(self, tree: ast.AST) -> frozenset[str]:
        names = {"Any", "dict", "Dict", "Mapping", "MutableMapping", "TypedDict",
                 "defaultdict", "OrderedDict", "Counter", "ChainMap"}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                names.update(item.asname for item in node.names if item.name in names and item.asname)
        aliases = [node for node in ast.walk(tree) if isinstance(node, ast.TypeAlias)]
        for _ in aliases:
            for node in aliases:
                if isinstance(node.name, ast.Name) and self._annotation(node.value, frozenset(names)):
                    names.add(node.name.id)
        return frozenset(names)

    def _annotation(self, annotation: ast.expr, forbidden: frozenset[str]) -> bool:
        if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
            try:
                annotation = ast.parse(annotation.value, mode="eval").body
            except SyntaxError:
                return False
        return any(isinstance(item, ast.Name) and item.id in forbidden
                   or isinstance(item, ast.Attribute) and item.attr in forbidden
                   for item in ast.walk(annotation))

    def _method(self, node: ast.FunctionDef | ast.AsyncFunctionDef,
                forbidden: frozenset[str]) -> tuple[str, ...]:
        args = node.args
        annotations = [arg.annotation for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs)
                       if arg.annotation is not None]
        if node.returns is not None:
            annotations.append(node.returns)
        errors = []
        if any(self._annotation(item, forbidden) for item in annotations):
            errors.append("ENG-005 Dictionary or Any is not an application contract: " + node.name)
        mappings: set[str] = set()
        assignments = [item for item in ast.walk(node) if isinstance(item, (ast.Assign, ast.AnnAssign))]
        for _ in assignments:
            for item in assignments:
                targets = item.targets if isinstance(item, ast.Assign) else [item.target]
                if item.value is not None and self._mapping(item.value, (forbidden, mappings)):
                    mappings.update(ast.unparse(target) for target in targets)
        for returned in ast.walk(node):
            if isinstance(returned, ast.Return) and returned.value is not None and self._mapping(
                    returned.value, (forbidden, mappings)):
                errors.append("ENG-005 Dictionary returned across a method boundary: " + node.name)
        return tuple(errors)

    def _mapping(self, value: ast.expr, known: tuple[frozenset[str], set[str]]) -> bool:
        forbidden, mappings = known
        if isinstance(value, (ast.Dict, ast.DictComp)) or ast.unparse(value) in mappings:
            return True
        if isinstance(value, ast.Call):
            name = value.func.id if isinstance(value.func, ast.Name) else (
                value.func.attr if isinstance(value.func, ast.Attribute) else "")
            return name in forbidden or name in ("asdict", "vars")
        return False

    def _record(self, node: ast.ClassDef, forbidden: frozenset[str]) -> tuple[str, ...]:
        if any(self._annotation(base, forbidden) for base in node.bases):
            return ("ENG-005 Dictionary-based class is not a typed record: " + node.name,)
        dataclass = any(ast.unparse(item).split("(")[0].endswith("dataclass")
                        for item in node.decorator_list)
        if not dataclass:
            return ()
        return tuple("ENG-005 Dictionary field in dataclass contract: " + node.name
                     for item in node.body if isinstance(item, ast.AnnAssign)
                     and not ast.unparse(item.annotation).startswith("ClassVar")
                     and self._annotation(item.annotation, forbidden))
