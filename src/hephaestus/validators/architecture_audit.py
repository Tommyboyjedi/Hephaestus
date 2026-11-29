import ast
from pathlib import Path

from hephaestus.data_classes.architecture.audit_services import AuditServices
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.source_index import SourceIndex


class ArchitectureAudit:
    def __init__(self, services: AuditServices) -> None:
        self.services = services

    def audit(self, root: Path) -> tuple[str, ...]:
        registry = self.services.registry.load(root)
        source = self.services.registry.index(root)
        errors = list(self._registration(registry, source))
        for module in source.modules:
            if sum(isinstance(node, ast.ClassDef) for node in ast.walk(module.tree)) != sum(
                    isinstance(node, ast.ClassDef) for node in module.tree.body):
                errors.append(module.name + ": nested classes are not allowed")
            errors.extend(module.name + ": " + issue
                          for issue in self.services.syntax.inspect(module.tree))
            errors.extend(self.services.syntax.inspect_package(module.path, module.tree))
        source_paths = tuple(module.path for module in source.modules)
        for directory in (root / 'tests', root / 'scripts'):
            for path in sorted(directory.rglob('*.py')):
                tree = ast.parse(path.read_text())
                errors.extend(str(path.relative_to(root)) + ': ' + issue for issue in
                              self.services.syntax.inspect(tree, "test" if directory.name == "tests" else "application"))
                errors.extend(self.services.syntax.inspect_package(path.relative_to(root).as_posix(), tree))
                if directory.name == 'tests':
                    errors.extend(self.services.syntax.inspect_mirror(
                        path.relative_to(root).as_posix(), source_paths))
        for entry in registry.exceptions:
            if not self.services.bindings.exception_valid(entry, source):
                errors.append(entry.name + ": exception is stale or now contains additional behaviour")
        for binding in registry.bindings:
            errors.extend(self.services.bindings.check(binding, source))
        errors.extend(self._dependencies(source, registry))
        errors.extend(self.services.duplication.inspect(source))
        errors.extend(self._examples(root))
        return tuple(errors)

    def _examples(self, root: Path) -> tuple[str, ...]:
        examples = root / "examples"
        projects = tuple(sorted(path.parent for path in examples.rglob("architecture.json")))
        errors: list[str] = []
        for path in examples.rglob("*.py"):
            if not any(path.is_relative_to(project) for project in projects):
                errors.append("Unregistered example project: " + path.relative_to(root).as_posix())
        for project in projects:
            errors.extend(project.relative_to(root).as_posix() + ": " + issue
                          for issue in self.audit(project))
        return tuple(errors)

    def _registration(self, registry: Registry, source: SourceIndex) -> tuple[str, ...]:
        names = source.class_names()
        implementations = [item.implementation for item in registry.bindings]
        exceptions = [item.name for item in registry.exceptions]
        ports = {item.port for item in registry.bindings}
        errors = []
        if len({item.name for item in source.modules}) != len(source.modules):
            errors.append("Duplicate source module identity")
        if (len(set(implementations + exceptions)) != len(implementations + exceptions)
                or ports & (set(implementations) | set(exceptions))):
            errors.append("Duplicate or overlapping architecture registry entry")
        registered = set(implementations) | set(exceptions) | ports
        errors.extend("Unregistered class: " + key for key in sorted(names - registered))
        errors.extend("Stale registry entry: " + key for key in sorted(registered - names))
        return tuple(errors)

    def _dependencies(self, source: SourceIndex, registry: Registry) -> tuple[str, ...]:
        concrete = {item.implementation.split(".")[-1] for item in registry.bindings}
        errors = []
        for module in source.modules:
            if "factories" in Path(module.path).parts[:-1]:
                continue
            for node in ast.walk(module.tree):
                if isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name in concrete or alias.name == "*":
                            errors.append(module.name + ": concrete service import outside composition")
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in concrete:
                    errors.append(module.name + ": concrete dependency " + node.id)
                if isinstance(node, ast.Attribute) and node.attr in concrete:
                    errors.append(module.name + ": qualified concrete dependency " + node.attr)
        return tuple(errors)
