import ast
import json
import keyword
import re
from dataclasses import asdict

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError


class V2CompositionRenderer:
    def compose(self, request: V2DesignRequest, base: V2DesignArtifacts) -> V2DesignArtifacts:
        plan = request.composition
        if plan is None or base.deferred_scaffold.content is None or base.composition_files:
            raise EngineeringError("V2 composition requires a verified ordinary contract")
        intent = plan.intent
        interface = self._identity(request, (plan.protocol_path, intent.protocol_name, "interfaces"))
        implementation = self._identity(request, (plan.implementation_path, intent.implementation_name, "services"))
        names = {identity.rsplit(".", 1)[-1] for binding in base.registry.bindings
                 for identity in (binding.implementation, binding.port)}
        names.update(item.name.rsplit(".", 1)[-1] for item in base.registry.exceptions)
        if (len({request.target, plan.protocol_path, plan.implementation_path}) != 3
                or len({intent.protocol_name, intent.implementation_name}) != 2
                or names & {intent.protocol_name, intent.implementation_name}):
            raise EngineeringError("V2 composition identities overlap existing architecture")
        cls = ast.parse(base.deferred_scaffold.content).body[0]
        if not isinstance(cls, ast.ClassDef):
            raise EngineeringError("V2 composition requires an ordinary consumer scaffold")
        methods = tuple(node for node in cls.body if isinstance(node, ast.FunctionDef))
        if (len(methods) != len(intent.method_names) or not methods
                or len(set(intent.method_names)) != len(methods)
                or any(not name.isidentifier() or keyword.iskeyword(name) or name.startswith("_")
                       for name in intent.method_names)):
            raise EngineeringError("V2 composition requires unique public mapped methods")
        prefix = request.policy.safe_path(plan.import_root) if plan.import_root != "." else None
        relative = request.policy.safe_path(plan.protocol_path)
        package = request.policy.safe_path(request.package_root)
        if prefix is not None and (not relative.is_relative_to(prefix) or not package.is_relative_to(prefix)):
            raise EngineeringError("V2 composition import root does not contain Protocol")
        module = ".".join((relative.relative_to(prefix) if prefix is not None else relative).with_suffix("").parts)
        protocol_methods, scaffold_methods, consumer_methods = [], [], []
        for method, name in zip(methods, intent.method_names, strict=True):
            original = self._signature(method, method.name)
            signature = self._signature(method, name)
            arguments = ", ".join(arg.arg for arg in method.args.args[1:])
            protocol_methods.append("    " + signature + " ...")
            scaffold_methods.append("    " + signature + "\n        raise NotImplementedError")
            call = "self._dependency." + name + "(" + arguments + ")"
            statement = call if isinstance(method.returns, ast.Constant) and method.returns.value is None else "return " + call
            consumer_methods.append("    " + original + "\n        " + statement)
        protocol = FileChange(plan.protocol_path, "from typing import Protocol\n\n\nclass " +
                              intent.protocol_name + "(Protocol):\n" + "\n\n".join(protocol_methods) + "\n")
        scaffold = FileChange(plan.implementation_path, "class " + intent.implementation_name + ":\n" +
                              "\n\n".join(scaffold_methods) + "\n")
        consumer = FileChange(request.target, f"from {module} import {intent.protocol_name}\n\n\n"
                              f"class {base.symbol.name}:\n"
                              f"    def __init__(self, dependency: {intent.protocol_name}) -> None:\n"
                              "        self._dependency = dependency\n\n" + "\n\n".join(consumer_methods) + "\n")
        identity = base.registry.bindings[-1].implementation
        binding = Binding(implementation, interface, identity.rpartition(".")[0], "self._dependency",
                          (identity + ".__init__.dependency",))
        registry = Registry((*base.registry.bindings, binding), base.registry.exceptions)
        change = FileChange("architecture.json", json.dumps(asdict(registry), indent=2, ensure_ascii=False) + "\n")
        for file in (protocol, consumer, scaffold):
            self._validate_file(request, file)
        if change.content is None or len(change.content.encode()) > request.policy.limits.file_bytes:
            raise EngineeringError("V2 composition registry exceeds configured size")
        symbol = V2SymbolDeclaration(scaffold.path, intent.implementation_name, intent.method_names)
        return V2DesignArtifacts(registry, change, symbol, scaffold, (protocol, consumer))

    def _identity(self, request: V2DesignRequest, authority: tuple[str, str, str]) -> str:
        name, class_name, category = authority
        policy = request.policy
        relative = policy.safe_path(name)
        package = policy.safe_path(request.package_root)
        target = request.root / relative
        if (name not in request.approved_source_paths or not policy.matches(name, policy.source)
                or policy.is_protected(name) or request.manifest.contains(name) or target.exists()
                or not target.parent.is_dir() or target.is_symlink() or any(parent.is_symlink() for parent in target.parents)
                or not relative.is_relative_to(package) or relative.suffix != ".py"):
            raise EngineeringError("V2 composition requires an approved absent auxiliary path")
        parts = relative.relative_to(package).with_suffix("").parts
        snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", class_name)).lower()
        if (len(parts) < 2 or parts[0] != category or parts[-1] != snake or not class_name[:1].isupper()
                or any(not part.isidentifier() or keyword.iskeyword(part) for part in (*parts, class_name))):
            raise EngineeringError("V2 composition class does not match approved module")
        return ".".join((*parts, class_name))

    def _signature(self, method: ast.FunctionDef, name: str) -> str:
        if method.returns is None:
            raise EngineeringError("V2 composition requires a typed contract")
        return f"def {name}({ast.unparse(method.args)}) -> {ast.unparse(method.returns)}:"

    def _validate_file(self, request: V2DesignRequest, file: FileChange) -> None:
        if (file.content is None or len(file.content.encode()) > request.policy.limits.file_bytes
                or not (request.root / file.path).parent.is_dir()):
            raise EngineeringError("V2 composition artifact exceeds configured size")
        tree = ast.parse(file.content)
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if len(classes) != 1 or (classes[0].end_lineno or 0) - classes[0].lineno + 1 > request.policy.limits.class_lines:
            raise EngineeringError("V2 composition artifact exceeds class authority")
        compile(file.content, file.path, "exec")
