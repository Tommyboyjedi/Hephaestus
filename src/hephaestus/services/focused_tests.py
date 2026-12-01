import ast

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class FocusedTests:
    def validate(self, request: RoleRequest, proposal: FileProposal) -> tuple[str, ...]:
        if (request.role != Role.TESTER or request.evidence.active_behaviour is None
                or request.evidence.phase not in ("test_design", "test_functional", "test_refactor", "test_dispute_repair")):
            raise EngineeringError("Focused test additions require an authorized Tester commission")
        files = proposal.files
        if not files or len(files) > request.policy.limits.proposal_files:
            raise EngineeringError("Expected bounded nonempty focused test proposal")
        if len({item.path for item in files}) != len(files):
            raise EngineeringError("Duplicate focused test path")
        selectors: list[str] = []
        for item in files:
            try:
                selectors.extend(self._file(request, item))
            except (SyntaxError, UnicodeError) as error:
                raise EngineeringError("Invalid focused test source: " + str(error)) from error
        return tuple(selectors)

    def apply(self, request: RoleRequest, proposal: FileProposal) -> tuple[str, ...]:
        selectors = self.validate(request, proposal)
        for item in proposal.files:
            path = request.root / request.policy.safe_path(item.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            assert item.content is not None
            path.write_bytes(item.content.encode())
        return selectors

    def _file(self, request: RoleRequest, item: FileChange) -> tuple[str, ...]:
        name, content = item.path, item.content
        path = request.root / request.policy.safe_path(name)
        if (content is None or request.workspace.baseline.contains(name)
                or request.policy.is_protected(name) or not request.policy.matches(name, request.policy.tests)
                or not name.endswith(".py") or len(content.encode()) > request.policy.limits.file_bytes
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)):
            raise EngineeringError("Unauthorized focused test addition: " + name)
        tree = ast.parse(content)
        if request.evidence.phase != "test_design":
            self._reject_loading(tree)
        new_class = self._test_class(tree)
        count = 0
        if path.exists():
            if not path.is_file():
                raise EngineeringError("Focused test path is not a regular file")
            old = path.read_bytes()
            if not content.encode().startswith(old):
                raise EngineeringError("Previously accepted test bytes must be preserved: " + name)
            count = self._prefix(ast.parse(old), tree)
        else:
            request.workspace.validate(Role.TESTER, FileProposal("new focused test", (item,), "rationale"))
        members = new_class.body[count:]
        if not members or any(not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_")
                              or node.decorator_list for node in members):
            raise EngineeringError("Focused additions must be independent undecorated test methods")
        names = [node.name for node in new_class.body if isinstance(node, ast.FunctionDef)]
        if len(set(names)) != len(names):
            raise EngineeringError("Duplicate test method identity")
        return tuple(name + "::" + new_class.name + "::" + node.name
                     for node in members if isinstance(node, ast.FunctionDef))

    def _reject_loading(self, tree: ast.Module) -> None:
        unsupported = {"spec_from_file_location", "spec_from_loader", "module_from_spec",
                       "exec_module", "load_module", "import_module", "SourceFileLoader",
                       "SourcelessFileLoader", "__import__", "exec", "eval", "run_path", "run_module"}
        for node in ast.walk(tree):
            name = node.id if isinstance(node, ast.Name) else (
                node.attr if isinstance(node, ast.Attribute) else (
                    node.name.rsplit(".", 1)[-1] if isinstance(node, ast.alias) else ""))
            if name in unsupported:
                raise EngineeringError("Unsupported dynamic module loading in focused tests: " + name
                                       + "; use ordinary imports and controller guards")

    def _test_class(self, tree: ast.Module) -> ast.ClassDef:
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
        if (len(classes) != 1 or tree.body[-1] is not classes[0]
                or not classes[0].name.startswith("Test") or classes[0].bases or classes[0].decorator_list):
            raise EngineeringError("Focused test file must end in one ordinary pytest test class")
        return classes[0]

    def _prefix(self, old: ast.Module, new: ast.Module) -> int:
        before, after = self._test_class(old), self._test_class(new)
        count = len(before.body)
        appended = after.body[count:]
        after.body = after.body[:count]
        unchanged = ast.dump(old) == ast.dump(new)
        after.body.extend(appended)
        if not unchanged:
            raise EngineeringError("Focused test addition changed earlier test structure")
        return count
