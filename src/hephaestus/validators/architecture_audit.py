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
            module_path = 'src/hephaestus/' + module.name.replace('.', '/') + '.py'
            errors.extend(self.services.syntax.inspect_package(module_path, module.tree))
        source_paths = tuple('src/hephaestus/' + module.name.replace('.', '/') + '.py'
                             for module in source.modules)
        for directory in (root / 'tests', root / 'scripts'):
            for path in sorted(directory.rglob('*.py')):
                tree = ast.parse(path.read_text())
                errors.extend(str(path.relative_to(root)) + ': ' + issue for issue in
                              self.services.syntax.inspect_layout(tree))
                if directory.name == 'tests':
                    errors.extend(self.services.syntax.inspect_package(
                        path.relative_to(root).as_posix(), tree))
                    errors.extend(self.services.syntax.inspect_mirror(
                        path.relative_to(root).as_posix(), source_paths))
        for entry in registry.exceptions:
            if not self.services.bindings.exception_valid(entry, source):
                errors.append(entry.name + ": exception is stale or now contains additional behaviour")
        for binding in registry.bindings:
            errors.extend(self.services.bindings.check(binding, source))
        errors.extend(self._dependencies(source, registry))
        return tuple(errors)

    def _registration(self, registry: Registry, source: SourceIndex) -> tuple[str, ...]:
        names = source.class_names()
        implementations = [item.implementation for item in registry.bindings]
        exceptions = [item.name for item in registry.exceptions]
        ports = {item.port for item in registry.bindings}
        errors = []
        if not names:
            errors.append("No production classes found")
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
            if module.name.startswith("factories."):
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
