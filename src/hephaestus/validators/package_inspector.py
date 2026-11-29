import ast
import re
from pathlib import PurePosixPath

from hephaestus.configuration.package_rules import PackageRules
from hephaestus.interfaces.validation.package_dependency_port import PackageDependencyPort


class PackageInspector:
    def __init__(self, rules: PackageRules, dependencies: PackageDependencyPort) -> None:
        self.rules = rules
        self.dependencies = dependencies

    def inspect(self, path: str, tree: ast.Module) -> tuple[str, ...]:
        parts = PurePosixPath(path).parts
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if parts[-1] == "__init__.py":
            initializer_errors = self._initializer(tree)
            if any(part in self.rules.forbidden_packages for part in parts[:-1]):
                return (*initializer_errors, "ENG-020 Miscellaneous package: " + path)
            return initializer_errors
        category = "entrypoints" if parts[0] == "scripts" else self._category(parts)
        errors: list[str] = []
        if category not in self.rules.categories:
            errors.append("ENG-017 Unclassified package: " + path)
        if any(part in self.rules.forbidden_packages for part in parts[:-1]):
            errors.append("ENG-020 Miscellaneous package: " + path)
        aliases = tuple(node for node in tree.body if isinstance(node, ast.TypeAlias))
        if len(classes) != 1 or sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)) != 1:
            if not (not classes and category == "data_classes" and len(aliases) == 1
                    and parts[-1] ==
                    self._snake(ast.unparse(aliases[0].name)) + ".py"):
                errors.append("ENG-018 Expected one class per source file: " + path)
        else:
            node = classes[0]
            if parts[-1] != self._snake(node.name) + ".py" or aliases:
                errors.append("ENG-018 Class and module name do not match: " + node.name)
            if parts[0] != "tests" and not self._correct_kind(node, category):
                errors.append("ENG-017 Incorrect classification for " + node.name)
        if parts[0] == "tests" and category not in self.rules.categories:
            errors.append("ENG-021 Tests must mirror a source classification: " + path)
        errors.extend(self.dependencies.inspect(path, tree))
        return tuple(errors)

    def inspect_mirror(self, path: str, source_paths: tuple[str, ...]) -> tuple[str, ...]:
        parts = PurePosixPath(path).parts
        if parts[0] != "tests" or parts[-1] == "__init__.py":
            return ()
        directory = parts[1:-1]
        for name in source_paths:
            source = PurePosixPath(name).parts
            index = 2 if source[0] == "src" else 1
            if (source[0] != "tests" and source[-1].endswith(".py")
                    and source[-1] != "__init__.py" and directory
                    and source[index:index + len(directory)] == directory
                    and len(source) > index + len(directory)):
                return ()
        return ("ENG-021 No corresponding source directory for " + path,)

    def _initializer(self, tree: ast.Module) -> tuple[str, ...]:
        if any(not isinstance(node, ast.Pass) and not (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)) for node in tree.body):
            return ("ENG-018 Package initializers must be empty or contain a docstring only",)
        return ()

    def _category(self, parts: tuple[str, ...]) -> str:
        index = 2 if parts[0] == "src" else 1
        return parts[index] if len(parts) > index + 1 else ""

    def _snake(self, name: str) -> str:
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2",
                      re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)).lower()

    def _correct_kind(self, node: ast.ClassDef, category: str) -> bool:
        bases = {ast.unparse(base).split("[")[0].split(".")[-1] for base in node.bases}
        if "Protocol" in bases or "ABC" in bases:
            return category == "interfaces"
        if bases & {"Enum", "StrEnum", "IntEnum", "Flag", "IntFlag"}:
            return category == "enums"
        if bases & {"Exception", "RuntimeError", "ValueError", "TypeError"}:
            return category == "exceptions"
        dataclass = any(ast.unparse(item).split("(")[0].split(".")[-1] == "dataclass"
                        for item in node.decorator_list)
        return category in ("data_classes", "configuration") if dataclass else (
            category in self.rules.categories and category not in self.rules.abstract_categories)
