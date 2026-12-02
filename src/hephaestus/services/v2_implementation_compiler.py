import ast
from textwrap import dedent, indent

from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError


class V2ImplementationCompiler:
    def compile(self, request: V2ImplementationRequest) -> FileChange:
        design = request.design
        template = design.deferred_scaffold
        if template.content is None or template.path != design.symbol.path:
            raise EngineeringError("V2 implementation requires an approved deferred scaffold")
        if design.existing_source:
            return self._existing(request)
        tree = ast.parse(template.content)
        if (len(tree.body) != 1 or not isinstance(tree.body[0], ast.ClassDef)
                or tree.body[0].name != design.symbol.name or tree.body[0].bases
                or tree.body[0].decorator_list):
            raise EngineeringError("V2 implementation scaffold is not an ordinary approved class")
        cls = tree.body[0]
        if any(not isinstance(node, ast.FunctionDef) for node in cls.body):
            raise EngineeringError("V2 implementation scaffold has unsupported class members")
        methods = tuple(node for node in cls.body if isinstance(node, ast.FunctionDef))
        names = tuple(node.name for node in methods)
        proposed = {method.method: method.body for method in request.methods}
        if (not names or names != design.symbol.methods or len(set(names)) != len(names)
                or len(proposed) != len(request.methods) or set(proposed) != set(names)):
            raise EngineeringError("V2 Developer must supply exactly one body per approved method")
        for method in methods:
            method.body = self._body(proposed[method.name])
        ast.fix_missing_locations(tree)
        source = ast.unparse(tree) + "\n"
        if ast.dump(tree) != ast.dump(ast.parse(source)):
            raise EngineeringError("V2 implementation rendering changed approved syntax")
        compile(source, template.path, "exec")
        return FileChange(template.path, source)

    def _body(self, source: str) -> list[ast.stmt]:
        tree = ast.parse(dedent(source))
        prohibited = (ast.Import, ast.ImportFrom, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef,
                      ast.Lambda, ast.Global, ast.Nonlocal, ast.Yield, ast.YieldFrom)
        if not tree.body or all(isinstance(node, ast.Pass) or (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
                for node in tree.body):
            raise EngineeringError("V2 implementation body is empty or a placeholder")
        for node in ast.walk(tree):
            if isinstance(node, prohibited):
                raise EngineeringError("V2 method logic cannot declare imports, classes or helpers")
            if isinstance(node, (ast.Name, ast.Attribute)) and self._forbidden(node):
                raise EngineeringError("V2 method logic contains unsupported dynamic execution")
        return tree.body

    def _forbidden(self, node: ast.Name | ast.Attribute) -> bool:
        name = node.id if isinstance(node, ast.Name) else node.attr
        return name in {"__import__", "exec", "eval", "import_module", "module_from_spec",
                        "spec_from_loader", "spec_from_file_location", "exec_module",
                        "load_module", "run_path", "run_module"}

    def _existing(self, request: V2ImplementationRequest) -> FileChange:
        design = request.design
        source = design.deferred_scaffold.content
        if source is None:
            raise EngineeringError("V2 existing edit requires pinned source")
        tree = ast.parse(source)
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if len(classes) != 1 or classes[0].name != design.symbol.name:
            raise EngineeringError("V2 existing edit class identity differs")
        names = design.symbol.methods
        proposed = {method.method: method.body for method in request.methods}
        methods = tuple(node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name in names)
        if (not names or len(set(names)) != len(names) or len(methods) != len(names)
                or len(proposed) != len(request.methods) or set(proposed) != set(names)):
            raise EngineeringError("V2 Developer must supply exactly one body per approved existing method")
        lines = source.splitlines(keepends=True)
        for method in reversed(methods):
            first, last = method.body[0], method.end_lineno
            if (method.decorator_list or method.name.startswith("_") or last is None
                    or first.lineno <= method.lineno or first.col_offset != 8):
                raise EngineeringError("V2 existing edit requires an ordinary multiline public method")
            body = self._body(proposed[method.name])
            rendered = indent(ast.unparse(ast.Module(body=body, type_ignores=[])), "        ") + "\n"
            if lines[first.lineno - 1].endswith("\r\n"):
                rendered = rendered.replace("\n", "\r\n")
            lines[first.lineno - 1:last] = [rendered]
            method.body = body
        revised = "".join(lines)
        if ast.dump(tree) != ast.dump(ast.parse(revised)):
            raise EngineeringError("V2 existing edit changed protected syntax")
        compile(revised, design.symbol.path, "exec")
        return FileChange(design.symbol.path, revised)
