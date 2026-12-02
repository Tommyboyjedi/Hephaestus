import ast
import hashlib
import keyword
from pathlib import PurePosixPath

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.exceptions.engineering_error import EngineeringError


class V2SymbolCatalog:
    def build(self, request: V2SymbolRequest) -> tuple[V2Symbol, ...]:
        declarations = sorted(request.declarations, key=lambda item: (item.path, item.name))
        identities = {(item.path, item.name) for item in declarations}
        if not declarations or len(identities) != len(declarations):
            raise EngineeringError("V2 symbol declarations must be nonempty and unique")
        symbols = []
        for index, declaration in enumerate(declarations, 1):
            symbol = self._symbol(request, declaration)
            symbols.append(V2Symbol(f"SYM-{index:03d}", *symbol))
        if len({(symbol.module, symbol.name) for symbol in symbols}) != len(symbols):
            raise EngineeringError("V2 symbol catalog has ambiguous import identities")
        return tuple(symbols)

    def _symbol(self, request: V2SymbolRequest, declaration: V2SymbolDeclaration) -> tuple[str, str, str, tuple[str, ...], bool]:
        policy = request.policy
        relative = policy.safe_path(declaration.path)
        if relative.suffix != ".py" or relative.name == "__init__.py":
            raise EngineeringError("V2 symbol path is not approved Python source")
        root = PurePosixPath(".") if request.import_root == "." else policy.safe_path(request.import_root)
        if not relative.is_relative_to(root):
            raise EngineeringError("V2 symbol is outside configured import root")
        parts = relative.relative_to(root).with_suffix("").parts
        names = (*parts, declaration.name, *declaration.methods)
        if not parts or any(not name.isidentifier() or keyword.iskeyword(name) for name in names):
            raise EngineeringError("Invalid V2 symbol or module identifier")
        if len(set(declaration.methods)) != len(declaration.methods):
            raise EngineeringError("Duplicate declared V2 method")
        path = request.root / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise EngineeringError("V2 symbol path traverses a symlink")
        if path.exists():
            if not path.is_file():
                raise EngineeringError("V2 source is not a regular file")
            methods = self._existing(request, declaration)
            return declaration.path, ".".join(parts), declaration.name, methods, False
        if (declaration.path not in request.approved_source_paths
                or not policy.matches(declaration.path, policy.source) or policy.is_protected(declaration.path)
                or request.source_manifest.contains(declaration.path)):
            raise EngineeringError("Prospective V2 symbol lacks exact approved source authority")
        if not declaration.methods:
            raise EngineeringError("Prospective V2 class requires approved method declarations")
        return declaration.path, ".".join(parts), declaration.name, declaration.methods, True

    def _existing(self, request: V2SymbolRequest, declaration: V2SymbolDeclaration) -> tuple[str, ...]:
        data = (request.root / declaration.path).read_bytes()
        if request.source_manifest.get(declaration.path) != hashlib.sha256(data).hexdigest():
            raise EngineeringError("Existing V2 symbol does not match verified source manifest")
        tree = ast.parse(data.decode("utf-8"))
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == declaration.name]
        if len(classes) != 1:
            raise EngineeringError("V2 class is absent or ambiguous in existing source")
        methods = tuple(node.name for node in classes[0].body if isinstance(node, ast.FunctionDef))
        if not set(declaration.methods) <= set(methods):
            raise EngineeringError("V2 declared method is absent in existing class")
        return declaration.methods or methods
