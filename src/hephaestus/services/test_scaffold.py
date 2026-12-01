import ast
from pathlib import PurePosixPath
from textwrap import dedent, indent

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.test_logic import TestLogic
from hephaestus.exceptions.engineering_error import EngineeringError


class TestScaffold:
    def assemble(self, request: RoleRequest, logic: TestLogic) -> FileProposal:
        focus = request.evidence.active_behaviour
        if (focus is None or not logic.tests or len(logic.tests) > request.policy.limits.behaviour_steps
                or any(not case.description.strip() for case in logic.tests)):
            raise EngineeringError("Expected bounded nonempty test logic for the active behaviour")
        name = self._target(request)
        path = request.root / name
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise EngineeringError("Symlink in controller test target")
        if path.exists() and not path.is_file():
            raise EngineeringError("Controller test target is not a regular file")
        class_name = "".join(part.capitalize() for part in path.stem.split("_"))
        before = path.read_bytes().decode("utf-8") if path.exists() else f"class {class_name}:\n"
        if path.exists():
            tree = ast.parse(before)
            if not tree.body or not isinstance(tree.body[-1], ast.ClassDef):
                raise EngineeringError("Existing campaign test class is absent")
            class_name = tree.body[-1].name
        methods, selectors = [], []
        identifier = focus.id.lower().replace("-", "_").replace(".", "_")
        for index, case in enumerate(logic.tests, 1):
            method = "test_" + identifier + (f"_{index:02d}" if index > 1 else "")
            body = self._body(request, case.body)
            methods.append(f"    def {method}(self) -> None:\n" + indent(body, "        ") + "\n")
            selectors.append(name + "::" + class_name + "::" + method)
        separator = ("\n" if before.endswith("\n") else "\n\n") if path.exists() else ""
        content = before + separator + "\n".join(methods)
        compile(content, name, "exec")
        trace = BehaviourTrace(focus.id, "Controller-commissioned selectors: " + ", ".join(selectors))
        return FileProposal("; ".join(case.description for case in logic.tests),
                            (FileChange(name, content),), "rationale", (trace,))

    def _target(self, request: RoleRequest) -> str:
        policy = request.policy
        exact = {name for name in policy.tests if not any(char in name for char in "*?[")}
        mirrored = set()
        for source in request.evidence.approved_source_paths:
            parts = policy.safe_path(source).parts
            index = 2 if parts[0] == "src" else 1
            if len(parts) > index and parts[-1].endswith(".py"):
                mirrored.add(str(PurePosixPath("tests", *parts[index:-1], "test_" + parts[-1])))
        candidates = exact if len(exact) == 1 else exact | mirrored
        permitted = {name for name in candidates if PurePosixPath(name).name.startswith("test_") and name.endswith(".py")
                     and policy.matches(name, policy.tests) and not policy.is_protected(name)
                     and not request.workspace.baseline.contains(name)}
        if len(permitted) != 1:
            raise EngineeringError("Controller requires one unambiguous authorized new test path")
        name = next(iter(permitted))
        policy.safe_path(name)
        return name

    def _body(self, request: RoleRequest, source: str) -> str:
        body = dedent(source).strip("\n")
        tree = ast.parse(body)
        if not any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
            raise EngineeringError("Test body must contain an assertion")
        if any(isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef,
                                ast.Return, ast.Yield, ast.YieldFrom)) for node in ast.walk(tree)):
            raise EngineeringError("Return only test statements, without helper definitions or early returns")
        guards = self._guards(request, tree)
        body = ast.unparse(tree)
        if guards:
            body = "from pathlib import Path as _hephaestus_path\n\n" + "\n".join(guards) + "\n" + body
        expected = ast.parse(body)
        wrapper = ast.parse("def _test():\n" + indent(body, "    ")).body[0]
        assert isinstance(wrapper, ast.FunctionDef)
        if ast.dump(expected) != ast.dump(ast.Module(body=wrapper.body, type_ignores=[])):
            raise EngineeringError("Test body meaning would change during scaffolding")
        return body

    def _guards(self, request: RoleRequest, tree: ast.Module) -> tuple[str, ...]:
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                   and node.level == 0}
        imports.update(alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                       for alias in node.names)
        guards = []
        for source in request.evidence.approved_source_paths:
            path = request.policy.safe_path(source)
            if path.suffix != ".py" or (request.root / path).exists():
                continue
            parts = path.with_suffix("").parts
            names = {".".join(parts), ".".join(parts[1:])} if parts[0] == "src" else {".".join(parts)}
            if names & imports:
                guards.append(f"assert _hephaestus_path({source!r}).is_file()")
        return tuple(guards)
