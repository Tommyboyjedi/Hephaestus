import ast
import hashlib
import re
from textwrap import indent

from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.engineering.v2_test_body_request import V2TestBodyRequest
from hephaestus.data_classes.engineering.v2_test_rejection import V2TestRejection
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_symbol_catalog_port import V2SymbolCatalogPort
from hephaestus.interfaces.engineering.v2_test_body_port import V2TestBodyPort


class V2TestCompiler:
    def __init__(self, catalog: V2SymbolCatalogPort, body: V2TestBodyPort) -> None:
        self.catalog = catalog
        self.body = body

    def compile(self, request: V2TestRenderRequest) -> V2RenderedTests:
        result = self.propose(request)
        if isinstance(result, V2TestRejection):
            raise EngineeringError(result.diagnostic)
        return result

    def propose(self, request: V2TestRenderRequest) -> V2RenderedTests | V2TestRejection:
        policy = request.symbols.policy
        if (not re.fullmatch(r"BH-[0-9]+(?:\.[0-9]+)*", request.behaviour_id)
                or not request.scenarios):
            raise EngineeringError("V2 test requires an active behaviour and nonempty scenarios")
        catalog = self.catalog.build(request.symbols)
        name, previous = self._target(request)
        class_name = "".join(part.capitalize() for part in name[:-3].split("/")[-1].split("_"))
        if previous:
            cls = self._existing(previous, class_name)
            existing = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}
        else:
            existing = set()
        methods, selectors = [], []
        for index, scenario in enumerate(request.scenarios, 1):
            identifier = request.behaviour_id.lower().replace("-", "_").replace(".", "_")
            method = "test_" + identifier + (f"_{index:02d}" if index > 1 else "")
            if method in existing:
                raise EngineeringError("V2 test identity already exists")
            try:
                body = self.body.render(V2TestBodyRequest(scenario, catalog, request.require_find_spec))
            except (EngineeringError, SyntaxError) as error:
                return V2TestRejection(f"Scenario {index}: {error}")
            self._verify_body(body)
            methods.append(f"    def {method}(self) -> None:\n" + indent(body, "        ") + "\n")
            selectors.append(name + "::" + class_name + "::" + method)
        prefix = previous + ("\n" if previous.endswith("\n") else "\n\n") if previous else f"class {class_name}:\n"
        content = prefix + "\n".join(methods)
        if len(content.encode()) > policy.limits.file_bytes:
            return V2TestRejection(f"V2 rendered test exceeds file byte limit {policy.limits.file_bytes}")
        try:
            compile(content, name, "exec")
        except SyntaxError as error:
            return V2TestRejection("V2 proposed test statements cannot compile: " + str(error))
        return V2RenderedTests(FileChange(name, content), tuple(selectors), catalog)

    def _target(self, request: V2TestRenderRequest) -> tuple[str, str]:
        policy = request.symbols.policy
        name = request.target
        relative = policy.safe_path(name)
        path = request.symbols.root / relative
        if (not policy.matches(name, policy.tests) or policy.is_protected(name)
                or request.baseline.contains(name) or not re.fullmatch(r"test_[a-z0-9_]+\.py", relative.name)
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)):
            raise EngineeringError("V2 test target is unauthorized or original")
        if path.exists():
            if not path.is_file():
                raise EngineeringError("V2 test target is not a regular file")
            data = path.read_bytes()
            if not data or hashlib.sha256(data).hexdigest() != request.accepted_tests.get(name):
                raise EngineeringError("V2 existing test is not a verified accepted campaign artifact")
            return name, data.decode("utf-8")
        if request.accepted_tests.contains(name):
            raise EngineeringError("V2 accepted test artifact is missing")
        return name, ""

    def _existing(self, previous: str, name: str) -> ast.ClassDef:
        tree = ast.parse(previous)
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
        if (len(classes) != 1 or tree.body[-1] is not classes[0] or classes[0].name != name
                or classes[0].bases or classes[0].decorator_list):
            raise EngineeringError("V2 prior test class is incompatible with append-only construction")
        return classes[0]

    def _verify_body(self, body: str) -> None:
        expected = ast.parse(body)
        method = ast.parse("def _test():\n" + indent(body, "    ")).body[0]
        if not isinstance(method, ast.FunctionDef) or ast.dump(expected) != ast.dump(
                ast.Module(body=method.body, type_ignores=[])):
            raise EngineeringError("V2 rendered test body changed meaning during wrapping")
