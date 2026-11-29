import ast
from pathlib import PurePosixPath

from hephaestus.configuration.package_rules import PackageRules


class PackageDependencyInspector:
    def __init__(self, rules: PackageRules) -> None:
        self.rules = rules

    def inspect(self, path: str, tree: ast.Module) -> tuple[str, ...]:
        parts = PurePosixPath(path).parts
        index = 2 if parts[0] == "src" else 1
        if len(parts) <= index or parts[0] == "tests" or parts[index] == "factories":
            return ()
        if parts[index] not in self.rules.categories:
            return ()
        package = parts[index - 1]
        errors: list[str] = []
        for node in ast.walk(tree):
            imports: tuple[str, ...] = ()
            if isinstance(node, ast.Import):
                imports = tuple(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if any(alias.name == "*" for alias in node.names):
                    errors.append("ENG-019 Wildcard imports are prohibited")
                imports = self._from(node, parts)
            for imported in imports:
                segments = imported.split(".")
                if segments[0] == "src":
                    segments = segments[1:]
                if (segments and segments[0] == package and len(segments) > 1
                        and segments[1] not in self.rules.abstract_categories):
                    errors.append("ENG-019 Concrete package dependency: " + imported)
        return tuple(errors)

    def _from(self, node: ast.ImportFrom, parts: tuple[str, ...]) -> tuple[str, ...]:
        if any(alias.name == "*" for alias in node.names):
            return (".".join(parts[:-1]) + ".*",)
        if node.level:
            prefix = parts[:-node.level]
            module = ".".join((*prefix, *((node.module or "").split("."))))
            module = module.rstrip(".")
        else:
            module = node.module or ""
        return tuple(module + "." + alias.name for alias in node.names)
