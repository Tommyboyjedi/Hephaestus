import ast
import hashlib
from dataclasses import replace
from textwrap import indent

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.data_classes.engineering.v2_test_body_request import V2TestBodyRequest
from hephaestus.data_classes.engineering.v2_test_repair_request import V2TestRepairRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_test_body_port import V2TestBodyPort


class V2TestRepairCompiler:
    def __init__(self, body: V2TestBodyPort) -> None:
        self.body = body

    def compile(self, request: V2TestRepairRequest) -> V2LeafContext:
        context, logic = request.context, request.logic
        tests = context.tests
        if tests is None or tests.file.content is None or context.state.frozen_tests:
            raise EngineeringError("V2 test repair requires provisional generated tests")
        original = tests.file.content
        methods = {node.name: node for node in self._methods(original)}
        if logic.method not in methods or not any(
                selector.endswith("::" + logic.method) for selector in tests.selectors):
            raise EngineeringError("V2 test repair requires a commissioned test method")
        method = methods[logic.method]
        ids = self._ids(method, tests.catalog)
        body = self.body.render(V2TestBodyRequest(
            V2LogicScenario("Compliance repair", ids, logic.body), tests.catalog,
            context.request.require_find_spec))
        lines = original.splitlines(keepends=True)
        imports = tuple(node for node in method.body if isinstance(node, ast.ImportFrom))
        generated = ast.parse(body)
        generated_imports = tuple(node for node in generated.body if isinstance(node, ast.ImportFrom))
        if not imports or not generated_imports or sorted(map(ast.dump, imports)) != sorted(map(ast.dump, generated_imports)):
            raise EngineeringError("V2 test repair changed approved imports")
        end = imports[-1].end_lineno
        new_end = generated_imports[-1].end_lineno
        if end is None or new_end is None:
            raise EngineeringError("V2 test repair requires import boundaries")
        while end < len(lines) and not lines[end].strip():
            end += 1
        prefix = "".join(lines[method.lineno:end])
        revised_body = prefix + indent("\n".join(body.splitlines()[new_end:]).lstrip("\n"), "        ") + "\n"
        revised = ast.parse("def _repair():\n" + revised_body).body[0]
        if self._protected(method) != self._protected(revised):
            raise EngineeringError("V2 test repair changed assertions, imports or guards")
        if method.end_lineno is None:
            raise EngineeringError("V2 test repair requires method source boundaries")
        content = "".join(lines[:method.lineno]) + revised_body + "".join(lines[method.end_lineno:])
        compile(content, tests.file.path, "exec")
        if content == original or len(content.encode()) > context.request.policy.limits.file_bytes:
            raise EngineeringError("V2 test repair unchanged or oversized")
        return self._update(context, content)

    def _methods(self, source: str) -> tuple[ast.FunctionDef, ...]:
        tree = ast.parse(source)
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.ClassDef):
            raise EngineeringError("V2 test repair requires generated class")
        return tuple(node for node in tree.body[0].body if isinstance(node, ast.FunctionDef))

    def _ids(self, method: ast.FunctionDef, catalog: tuple[V2Symbol, ...]) -> tuple[str, ...]:
        imports = [(node.module, alias.name) for node in method.body if isinstance(node, ast.ImportFrom)
                   for alias in node.names]
        return tuple(symbol.id for module, name in imports for symbol in catalog
                     if symbol.module == module and symbol.name == name)

    def _protected(self, tree: ast.AST) -> tuple[str, ...]:
        nodes = sorted((node for node in ast.walk(tree)
                        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Assert))),
                       key=lambda node: (node.lineno, node.col_offset))
        return tuple(ast.dump(node) for node in nodes)

    def _update(self, context: V2LeafContext, content: str) -> V2LeafContext:
        tests = context.tests
        if tests is None:
            raise EngineeringError("V2 test repair requires generated tests")
        methods = {node.name: node for node in self._methods(content)}
        lines = content.splitlines(keepends=True)
        groups = []
        start = 0
        for group in context.behaviour_tests:
            end = methods[group.selectors[-1].rsplit("::", 1)[-1]].end_lineno
            if end is None:
                raise EngineeringError("V2 test repair lost method boundaries")
            digest = hashlib.sha256("".join(lines[start:end]).strip().encode()).hexdigest()
            groups.append(replace(group, fingerprint=digest))
            start = end
        return replace(context, tests=replace(tests, file=FileChange(tests.file.path, content)),
                       behaviour_tests=tuple(groups))
