import ast

from hephaestus.data_classes.architecture.v2_protocol_shape import V2ProtocolShape
from hephaestus.exceptions.engineering_error import EngineeringError


class V2ProtocolShapeReader:
    def extract(self, source: str, name: str) -> V2ProtocolShape:
        tree = ast.parse(source)
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name)
        if len(classes) != 1 or tuple(ast.unparse(base) for base in classes[0].bases) != ("Protocol",):
            raise EngineeringError("V2 scaffold requires an existing explicit structural Protocol")
        members = tuple(node for node in classes[0].body if not (
            isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)))
        if not members or any(not isinstance(node, ast.FunctionDef) for node in members):
            raise EngineeringError("V2 scaffold requires ordinary synchronous Protocol methods")
        methods = tuple(node for node in members if isinstance(node, ast.FunctionDef))
        if len({node.name for node in methods}) != len(methods):
            raise EngineeringError("Duplicate Protocol method")
        return V2ProtocolShape(tuple(node.name for node in methods), tuple(self._signature(node) for node in methods))

    def _signature(self, node: ast.FunctionDef) -> str:
        args = node.args
        if (node.decorator_list or node.type_params or node.name.startswith("_") or args.posonlyargs
                or args.kwonlyargs or args.vararg or args.kwarg or args.defaults
                or not args.args or args.args[0].arg != "self" or len(args.args) > 3
                or node.returns is None or any(arg.annotation is None for arg in args.args[1:])):
            raise EngineeringError("Unsupported V2 Protocol signature: " + node.name)
        annotations = (node.returns, *(arg.annotation for arg in args.args[1:]))
        if any(annotation is None or not self._annotation(annotation) for annotation in annotations):
            raise EngineeringError("V2 Protocol signature requires supported builtin annotations")
        return f"def {node.name}({ast.unparse(args)}) -> {ast.unparse(node.returns)}:"

    def _annotation(self, node: ast.expr) -> bool:
        allowed = {"str", "int", "float", "bool", "bytes", "object", "list", "tuple", "set", "frozenset"}
        return all(isinstance(item, (ast.Subscript, ast.Tuple, ast.Load, ast.BitOr))
                   or (isinstance(item, ast.BinOp) and isinstance(item.op, ast.BitOr))
                   or (isinstance(item, ast.Name) and item.id in allowed)
                   or (isinstance(item, ast.Constant) and (item.value is None or item.value is Ellipsis))
                   for item in ast.walk(node))
