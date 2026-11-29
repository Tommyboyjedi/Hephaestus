import ast

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.architecture.syntax_services import SyntaxServices


class SyntaxInspector:
    def __init__(self, limits: EngineeringLimits, services: SyntaxServices) -> None:
        self.limits = limits
        self.services = services

    def inspect(self, tree: ast.AST, mode: str = "application") -> tuple[str, ...]:
        errors = list(self._inspect_layout(tree))
        methods = {id(child): node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)
                   for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                owner = methods.get(id(node), "")
                framework = mode == "test" and self._pytest_method(node, owner)
                errors.extend(self._signature(node, (bool(owner), framework)))
            elif isinstance(node, (ast.If, ast.Match)):
                arms = self._arms(node) if isinstance(node, ast.If) else len(node.cases)
                if arms > self.limits.branches:
                    errors.append(f"ENG-006 {arms} conditional branches (limit 3)")
        return tuple(errors)

    def inspect_package(self, path: str, tree: ast.Module) -> tuple[str, ...]:
        return self.services.packages.inspect(path, tree)

    def inspect_mirror(self, path: str, source_paths: tuple[str, ...]) -> tuple[str, ...]:
        return self.services.packages.inspect_mirror(path, source_paths)

    def _inspect_layout(self, tree: ast.AST) -> tuple[str, ...]:
        errors = list(self.services.boundaries.inspect_boundaries(tree))
        methods = {id(child) for node in ast.walk(tree) if isinstance(node, ast.ClassDef)
                   for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and id(node) not in methods:
                errors.append("ENG-001 Unapproved standalone function: " + node.name)
            if isinstance(node, ast.ClassDef) and (
                    (node.end_lineno or node.lineno) - node.lineno + 1 > self.limits.class_lines):
                errors.append("ENG-002 Class exceeds 100 lines: " + node.name +
                              " (100 physical lines maximum)")
        if isinstance(tree, ast.Module):
            errors.extend(self._module_values(tree))
        return tuple(errors)

    def _module_values(self, tree: ast.Module) -> tuple[str, ...]:
        errors: list[str] = []
        pending: list[ast.AST] = list(tree.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                errors.append(f"ENG-008 module-level variable at line {node.lineno}")
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            pending.extend(child for child in ast.iter_child_nodes(node)
                           if isinstance(child, (ast.stmt, ast.ExceptHandler, ast.match_case)))
        return tuple(errors)

    def _signature(self, node: ast.FunctionDef | ast.AsyncFunctionDef,
                   context: tuple[bool, bool]) -> tuple[str, ...]:
        method, framework = context
        args = node.args
        positional = [*args.posonlyargs, *args.args]
        if method and positional and positional[0].arg in ("self", "cls"):
            positional = positional[1:]
        substantive = [*positional, *args.kwonlyargs]
        errors: list[str] = []
        if (not framework and len(substantive) > self.limits.parameters) or args.vararg or args.kwarg:
            errors.append("ENG-004 Too many substantive parameters (limit: two substantive parameters)")
        if node.returns is None or any(arg.annotation is None for arg in substantive):
            errors.append("ENG-005 Missing type annotation")
        return tuple(f"{node.name}: {error}" for error in errors)

    def _pytest_method(self, node: ast.FunctionDef | ast.AsyncFunctionDef, owner: str) -> bool:
        if not owner.startswith("Test"):
            return False
        return node.name.startswith("test_") or any(
            ast.unparse(item).split("(")[0] == "pytest.fixture" for item in node.decorator_list)

    def _arms(self, node: ast.If) -> int:
        arms = 1
        while node.orelse:
            if (len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)
                    and node.orelse[0].col_offset == node.col_offset):
                node = node.orelse[0]
                arms += 1
            else:
                return arms + 1
        return arms
