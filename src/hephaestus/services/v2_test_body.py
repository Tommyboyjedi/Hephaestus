import ast
import math
from textwrap import dedent

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.data_classes.engineering.v2_literal import V2Literal
from hephaestus.data_classes.engineering.v2_test_body_request import V2TestBodyRequest
from hephaestus.exceptions.engineering_error import EngineeringError


class V2TestBody:
    def render(self, request: V2TestBodyRequest) -> str:
        scenario = request.scenario
        ids = (scenario.symbol_id,) if isinstance(scenario, V2CallScenario) else scenario.symbols
        symbols = self._resolve(request.catalog, ids)
        if not scenario.description.strip():
            raise EngineeringError("V2 test scenario requires a description")
        if isinstance(scenario, V2CallScenario):
            body = self._call(scenario, symbols[0])
        else:
            body = self._logic(scenario.body, symbols)
        bindings = self._bindings(symbols, request.require_find_spec)
        return "\n".join((*bindings, "", body))

    def _resolve(self, catalog: tuple[V2Symbol, ...], ids: tuple[str, ...]) -> tuple[V2Symbol, ...]:
        index = {symbol.id: symbol for symbol in catalog}
        if not ids or len(set(ids)) != len(ids) or any(identifier not in index for identifier in ids):
            raise EngineeringError("V2 test references missing, duplicate or unapproved symbols")
        selected = tuple(index[identifier] for identifier in ids)
        if len({symbol.name for symbol in selected}) != len(selected):
            raise EngineeringError("V2 test symbol names are ambiguous")
        return selected

    def _call(self, scenario: V2CallScenario, symbol: V2Symbol) -> str:
        if scenario.method not in symbol.methods or scenario.method.startswith("_"):
            raise EngineeringError("V2 call scenario requires an approved public method, not " + scenario.method +
                                   "; use constructor arguments for initialization")
        constructor = ", ".join(self._literal(value) for value in scenario.constructor)
        arguments = ", ".join(self._literal(value) for value in scenario.arguments)
        return f"assert {symbol.name}({constructor}).{scenario.method}({arguments}) == {self._literal(scenario.expected)}"

    def _literal(self, value: V2Literal) -> str:
        if type(value) not in (str, int, float, bool, type(None)) or (
                isinstance(value, float) and not math.isfinite(value)):
            raise EngineeringError("V2 scenario requires finite scalar literals")
        return repr(value)

    def _logic(self, source: str, symbols: tuple[V2Symbol, ...]) -> str:
        tree = ast.parse(dedent(source))
        self._strip_bound_imports(tree, symbols)
        names = {symbol.name for symbol in symbols}
        reserved = {"_v2_path", "_v2_find_spec"}
        prohibited = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef,
                      ast.ClassDef, ast.Lambda, ast.Return, ast.Yield, ast.YieldFrom, ast.Global, ast.Nonlocal)
        if not any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
            raise EngineeringError("V2 test logic requires an assertion")
        for node in ast.walk(tree):
            if isinstance(node, prohibited):
                raise EngineeringError("V2 test logic must not construct imports, wrappers or helpers; "
                                       "the Controller supplies selected imports and absence guards")
            if isinstance(node, ast.Name) and (node.id in reserved or (
                    isinstance(node.ctx, (ast.Store, ast.Del)) and node.id in names)):
                raise EngineeringError("V2 test logic cannot shadow controller bindings")
            if isinstance(node, (ast.Name, ast.Attribute)) and self._forbidden(node):
                raise EngineeringError("V2 test logic contains unsupported dynamic loading")
        body = ast.unparse(tree)
        if ast.dump(tree) != ast.dump(ast.parse(body)):
            raise EngineeringError("V2 test logic normalization changed meaning")
        return body

    def _strip_bound_imports(self, tree: ast.Module, symbols: tuple[V2Symbol, ...]) -> None:
        approved = {(symbol.module, symbol.name) for symbol in symbols}
        count = 0
        for statement in tree.body:
            if not isinstance(statement, ast.ImportFrom):
                break
            if statement.level or any(alias.asname is not None or (statement.module, alias.name) not in approved
                                      for alias in statement.names):
                raise EngineeringError("V2 test logic imports must exactly match approved symbol bindings")
            count += 1
        tree.body = tree.body[count:]

    def _forbidden(self, node: ast.Name | ast.Attribute) -> bool:
        name = node.id if isinstance(node, ast.Name) else node.attr
        return name in {"__import__", "exec", "eval", "import_module", "module_from_spec",
                        "spec_from_loader", "spec_from_file_location", "exec_module", "load_module",
                        "SourceFileLoader", "SourcelessFileLoader", "run_path", "run_module"}

    def _bindings(self, symbols: tuple[V2Symbol, ...], find_spec: bool) -> tuple[str, ...]:
        existing = tuple(sorted(f"from {symbol.module} import {symbol.name}" for symbol in symbols
                                if not symbol.prospective))
        missing = tuple(symbol for symbol in symbols if symbol.prospective)
        if not missing:
            return existing
        helper = ("from importlib.util import find_spec as _v2_find_spec" if find_spec else
                  "from pathlib import Path as _v2_path")
        bindings = [helper, "", *existing, ""] if existing else [helper]
        for symbol in missing:
            guard = (f"assert _v2_find_spec({symbol.module!r}) is not None" if find_spec else
                     f"assert _v2_path({symbol.path!r}).is_file()")
            bindings.extend((guard, f"from {symbol.module} import {symbol.name}"))
        return tuple(bindings)
