import ast

from hephaestus.data_classes.architecture.v2_legacy_consumer_artifact import (
    V2LegacyConsumerArtifact,
)
from hephaestus.data_classes.architecture.v2_legacy_consumer_request import V2LegacyConsumerRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LegacyConsumer:
    def compile(self, request: V2LegacyConsumerRequest) -> V2LegacyConsumerArtifact:
        plan, source = request.plan, request.source
        tree = ast.parse(source)
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if len(classes) != 1 or classes[0].name != plan.consumer_name or classes[0].bases:
            raise EngineeringError("V2 legacy migration requires an ordinary consumer class")
        constructors = tuple(node for node in classes[0].body if isinstance(node, ast.FunctionDef)
                             and node.name == "__init__" and not node.decorator_list)
        if len(constructors) != 1:
            raise EngineeringError("V2 legacy migration requires one ordinary constructor")
        constructor = constructors[0]
        arguments = tuple(arg for arg in constructor.args.args if arg.arg == plan.parameter)
        if len(arguments) != 1 or not isinstance(arguments[0].annotation, ast.Name):
            raise EngineeringError("V2 legacy migration requires one concrete constructor annotation")
        annotation = arguments[0].annotation
        uses = tuple(node for node in ast.walk(tree) if isinstance(node, ast.Name)
                     and node.id == request.implementation_name)
        if uses != (annotation,):
            raise EngineeringError("V2 legacy migration concrete name has other uses")
        imports = tuple(node for node in tree.body if isinstance(node, ast.ImportFrom)
                        and node.module == request.implementation_module and not node.level
                        and len(node.names) == 1 and node.names[0].name == request.implementation_name
                        and node.names[0].asname is None)
        if len(imports) != 1 or annotation.id != request.implementation_name:
            raise EngineeringError("V2 legacy migration requires one exact concrete import")
        receiver = self._receiver(constructor, plan.parameter)
        lines = source.splitlines(keepends=True)
        imported = imports[0]
        old_import = f"from {request.implementation_module} import {request.implementation_name}"
        new_import = f"from {request.protocol_module} import {plan.protocol_name}"
        if imported.end_lineno != imported.lineno or lines[imported.lineno - 1].rstrip("\r\n") != old_import:
            raise EngineeringError("V2 legacy migration requires a simple import statement")
        line = lines[annotation.lineno - 1]
        old_annotation = f"{plan.parameter}: {request.implementation_name}"
        if line.count(old_annotation) != 1:
            raise EngineeringError("V2 legacy migration requires a simple constructor annotation")
        lines[imported.lineno - 1] = lines[imported.lineno - 1].replace(old_import, new_import, 1)
        lines[annotation.lineno - 1] = line.replace(old_annotation, f"{plan.parameter}: {plan.protocol_name}", 1)
        imported.module = request.protocol_module
        imported.names[0].name = plan.protocol_name
        annotation.id = plan.protocol_name
        revised = "".join(lines)
        if ast.dump(tree) != ast.dump(ast.parse(revised)):
            raise EngineeringError("V2 legacy migration changed consumer behavior syntax")
        compile(revised, plan.consumer_path, "exec")
        return V2LegacyConsumerArtifact(FileChange(plan.consumer_path, revised), receiver)

    def _receiver(self, constructor: ast.FunctionDef, parameter: str) -> str:
        targets = tuple(node.targets[0] for node in constructor.body if isinstance(node, ast.Assign)
                        and len(node.targets) == 1 and isinstance(node.value, ast.Name)
                        and node.value.id == parameter and isinstance(node.targets[0], ast.Attribute)
                        and isinstance(node.targets[0].value, ast.Name) and node.targets[0].value.id == "self")
        if len(targets) != 1:
            raise EngineeringError("V2 legacy migration requires direct constructor injection")
        return ast.unparse(targets[0])
