import ast

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_existing_source_files import V2ExistingSourceFiles
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError


class V2ExistingSourceDesign:
    def prepare(self, request: V2DesignRequest, pinned: V2ExistingSourceFiles) -> V2DesignArtifacts:
        authority, policy = request.existing, request.policy
        relative, package = policy.safe_path(request.target), policy.safe_path(request.package_root)
        if (authority is None or request.composition is not None or not relative.is_relative_to(package)
                or relative.suffix != ".py" or request.target not in request.approved_source_paths
                or not policy.matches(request.target, policy.source) or policy.is_protected(request.target)):
            raise EngineeringError("V2 existing source requires exact approved authority")
        identity = ".".join((*relative.relative_to(package).with_suffix("").parts, authority.class_name))
        registry_text, registry = pinned.registry_text, pinned.registry
        if sum(item.implementation == identity for item in registry.bindings) != 1:
            raise EngineeringError("V2 existing source requires one registered implementation")
        if request.choice != V2BindingChoice(identity, authority.class_name):
            raise EngineeringError("V2 existing source identity differs from approved binding")
        source = pinned.source
        classes = tuple(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef))
        if (len(classes) != 1 or classes[0].name != authority.class_name or classes[0].bases
                or classes[0].decorator_list or not authority.methods or len(set(authority.methods)) != len(authority.methods)
                or not set(authority.methods) <= {node.name for node in classes[0].body
                    if isinstance(node, ast.FunctionDef) and not node.name.startswith("_") and not node.decorator_list}):
            raise EngineeringError("V2 existing source requires approved ordinary public methods")
        return V2DesignArtifacts(registry, FileChange("architecture.json", registry_text),
            V2SymbolDeclaration(request.target, authority.class_name, authority.methods),
            FileChange(request.target, source), existing_source=True)
