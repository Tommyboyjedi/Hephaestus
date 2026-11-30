from pathlib import Path

from hephaestus.data_classes.engineering.migration_proposal import MigrationProposal
from hephaestus.data_classes.engineering.workspace_settings import WorkspaceSettings
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class Workspace:
    def __init__(self, root: Path, services: WorkspaceSettings) -> None:
        self.root = root
        self.policy = services.policy
        self.inventory = services.inventory
        self.baseline = self.inventory.scan(root)
    def validate(self, role: Role, response: FileProposal) -> None:
        if not response.files or len(response.files) > self.policy.limits.proposal_files:
            raise EngineeringError("Expected bounded nonempty file replacements")
        changes: set[str] = set()
        for item in response.files:
            name, content = item.path, item.content
            self.policy.safe_path(name)
            if content is None:
                raise EngineeringError("Deletion is allowed only during mandatory normalization")
            if name in changes or len(content.encode()) > self.policy.limits.file_bytes:
                raise EngineeringError("Duplicate or oversized replacement")
            self._authorize(role, name)
            changes.add(name)

    def apply(self, role: Role, response: FileProposal) -> tuple[str, ...]:
        self.validate(role, response)
        for item in response.files:
            path = self.root / item.path
            path.parent.mkdir(parents=True, exist_ok=True)
            assert item.content is not None
            path.write_text(item.content, encoding="utf-8")
        return tuple(sorted(item.path for item in response.files))

    def validate_migration(self, request: MigrationProposal) -> None:
        files = request.proposal.files
        if len(files) > self.policy.limits.proposal_files:
            raise EngineeringError("Normalization proposal exceeds batch limit")
        seen: set[str] = set()
        for item in files:
            name = item.path
            parts = self.policy.safe_path(name).parts
            is_test = self.policy.matches(name, self.policy.tests) or any(
                part in ("test", "tests") or part.startswith("test_") or part.endswith("_test.py")
                for part in parts)
            if (name not in request.scope or name in seen or not name.endswith(".py")
                    or self.policy.is_protected(name) or request.role not in (Role.TESTER, Role.DEVELOPER)
                    or is_test != (request.role == Role.TESTER)):
                raise EngineeringError("Unauthorized normalization path: " + name)
            path = self.root / name
            if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
                raise EngineeringError("Symlink in normalization path")
            if item.content is None and not path.is_file():
                raise EngineeringError("Normalization deletion must name existing file")
            if item.content is not None and (len(item.content.encode()) > self.policy.limits.file_bytes
                                            or path.exists() and not path.is_file()):
                raise EngineeringError("Invalid normalization replacement")
            seen.add(name)
        if request.role == Role.TESTER and any(item.content is None for item in files) and not any(
                item.content is not None for item in files):
            raise EngineeringError("Test migration must preserve tests in replacement files")
    def migrate(self, request: MigrationProposal) -> None:
        self.validate_migration(request)
        for item in request.proposal.files:
            path = self.root / item.path
            if item.content is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(item.content, encoding="utf-8")

    def _authorize(self, role: Role, name: str) -> None:
        if self.policy.is_protected(name):
            raise EngineeringError("Protected path: " + name)
        is_test = self.policy.matches(name, self.policy.tests) or any(
            part in ("test", "tests") or part.startswith("test_") or part.endswith("_test.py")
            for part in self.policy.safe_path(name).parts)
        allowed = (role == Role.TESTER and is_test and not self.baseline.contains(name)
                   and not (self.root / name).exists() and self.policy.matches(name, self.policy.tests))
        allowed |= (role == Role.DEVELOPER and not is_test and self.policy.matches(name, self.policy.source))
        if not allowed:
            raise EngineeringError("Unauthorized " + role.value + " path: " + name)
        path = self.root / name
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents
                                    if parent != self.root.parent):
            raise EngineeringError("Symlink in replacement path")
        if path.exists() and not path.is_file():
            raise EngineeringError("Not a regular file: " + name)

    def current_manifest(self) -> Manifest:
        return self.inventory.scan(self.root)

    def freeze_tests(self) -> Manifest:
        return Manifest(tuple(item for item in self.current_manifest().entries
                              if not self.baseline.contains(item.path)
                              or not self.policy.matches(item.path, self.policy.source)
                              or self.policy.matches(item.path, self.policy.tests)
                              or self.policy.is_protected(item.path)))

    def assert_frozen(self, frozen: Manifest) -> None:
        if not self.current_manifest().includes(frozen):
            raise EngineeringError("Protected candidate content changed")
