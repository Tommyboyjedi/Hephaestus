import hashlib
import io
import subprocess
import tarfile
from pathlib import Path

from .domain import EngineeringError, Role
from .policy import Policy, matches, protected, safe_path


def snapshot(repository: Path, revision: str, destination: Path) -> str:
    sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "--verify", "--end-of-options",
         revision + "^{commit}"], text=True).strip()
    archive = subprocess.check_output(["git", "-C", str(repository), "archive", sha])
    destination.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            safe_path(member.name.rstrip("/"))
            if not (member.isfile() or member.isdir()):
                raise EngineeringError("Nonregular tracked entry: " + member.name)
        tar.extractall(destination, filter="data")
    return sha


def manifest(root: Path) -> dict[str, str]:
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise EngineeringError("Nonregular candidate path: " + str(path))
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


class Workspace:
    def __init__(self, root: Path, policy: Policy) -> None:
        self.root = root
        self.policy = policy
        self.baseline = manifest(root)

    def apply(self, role: Role, response: dict[str, object]) -> tuple[str, ...]:
        raw = response.get("files")
        if not isinstance(raw, list) or not raw or len(raw) > 40:
            raise EngineeringError("Expected 1-40 file replacements")
        changes: dict[str, str] = {}
        for item in raw:
            if not isinstance(item, dict) or set(item) != {"path", "content"}:
                raise EngineeringError("Invalid file replacement")
            name, content = item["path"], item["content"]
            if not isinstance(name, str) or not isinstance(content, str):
                raise EngineeringError("Path and content must be strings")
            safe_path(name)
            if name in changes or len(content.encode()) > 512_000:
                raise EngineeringError("Duplicate or oversized replacement")
            self._authorize(role, name)
            changes[name] = content
        for name, content in changes.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return tuple(sorted(changes))

    def _authorize(self, role: Role, name: str) -> None:
        if protected(name) or matches(name, self.policy.immutable) or name in self.policy.authority:
            raise EngineeringError("Protected path: " + name)
        is_test = matches(name, self.policy.tests) or any(
            part in ("test", "tests") or part.startswith("test_") or part.endswith("_test.py")
            for part in safe_path(name).parts)
        allowed = (role == Role.TESTER and is_test and name not in self.baseline
                   and not (self.root / name).exists() and matches(name, self.policy.tests))
        allowed |= (role == Role.DEVELOPER and not is_test and matches(name, self.policy.source))
        if not allowed:
            raise EngineeringError("Unauthorized " + role.value + " path: " + name)
        path = self.root / name
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents
                                    if parent != self.root.parent):
            raise EngineeringError("Symlink in replacement path")
        if path.exists() and not path.is_file():
            raise EngineeringError("Not a regular file: " + name)

    def current_manifest(self) -> dict[str, str]:
        return manifest(self.root)

    def freeze_tests(self) -> dict[str, str]:
        return {name: digest for name, digest in manifest(self.root).items()
                if not matches(name, self.policy.source) or matches(name, self.policy.tests)
                or protected(name) or matches(name, self.policy.immutable)
                or name in self.policy.authority}

    def assert_frozen(self, frozen: dict[str, str]) -> None:
        current = manifest(self.root)
        if any(current.get(name) != digest for name, digest in frozen.items()):
            raise EngineeringError("Protected candidate content changed")
