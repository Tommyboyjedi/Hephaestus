import ast
import hashlib
from pathlib import Path

from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.repository.file_digest import FileDigest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class V2ArtifactWriter:
    def __init__(self, inventory: InventoryPort) -> None:
        self.inventory = inventory

    def apply(self, request: V2ArtifactRequest, change: FileChange) -> None:
        leaf, policy = request.leaf, request.leaf.policy
        relative = policy.safe_path(change.path)
        allowed = {V2ArtifactKind.REGISTRY: "architecture.json",
                   V2ArtifactKind.TEST: leaf.test_path, V2ArtifactKind.SOURCE: leaf.implementation_path}
        composition = leaf.composition
        if composition is not None and change.path in (leaf.source_path, composition.protocol_path):
            allowed[V2ArtifactKind.COMPOSITION] = change.path
        if (allowed.get(request.kind) != change.path or change.content is None
                or (request.append_test and request.kind != V2ArtifactKind.TEST)
                or (request.replace_source and request.kind != V2ArtifactKind.SOURCE)
                or (request.replace_test and request.kind != V2ArtifactKind.TEST)
                or (request.replace_test and request.append_test)):
            raise EngineeringError("V2 artifact is outside exact commissioned authority")
        content = change.content.encode("utf-8")
        if not content or len(content) > policy.limits.file_bytes:
            raise EngineeringError("Invalid V2 artifact size")
        path = leaf.root / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise EngineeringError("V2 artifact path traverses a symlink")
        if self.inventory.scan(leaf.root) != request.expected:
            raise EngineeringError("V2 artifact application has stale candidate evidence")
        self._authorize_write(request, (path, content))
        if not path.parent.is_dir():
            raise EngineeringError("V2 artifact parent must already exist")
        replacing = (request.kind == V2ArtifactKind.REGISTRY or request.append_test
                     or request.replace_source or request.replace_test)
        with path.open("wb" if replacing else "xb") as stream:
            stream.write(content)
        digest = FileDigest(change.path, hashlib.sha256(content).hexdigest())
        entries = tuple(item for item in request.expected.entries if item.path != change.path)
        expected = Manifest(tuple(sorted((*entries, digest), key=lambda item: item.path)))
        if self.inventory.scan(leaf.root) != expected:
            raise EngineeringError("V2 artifact application modified uncommissioned files")

    def _authorize_write(self, request: V2ArtifactRequest, artifact: tuple[Path, bytes]) -> None:
        leaf, policy = request.leaf, request.leaf.policy
        path, content = artifact
        name = path.relative_to(leaf.root).as_posix()
        if request.kind == V2ArtifactKind.REGISTRY:
            if (leaf.existing is not None or not path.is_file() or policy.matches(name, policy.immutable)
                    or name in policy.authority or not request.expected.contains(name)):
                raise EngineeringError("V2 registry replacement is not authorized")
            return
        if request.append_test:
            if (request.kind != V2ArtifactKind.TEST or policy.is_protected(name)
                    or not policy.matches(name, policy.tests) or leaf.baseline.contains(name)
                    or not request.expected.contains(name) or not path.is_file()
                    or not content.startswith(path.read_bytes()) or content == path.read_bytes()):
                raise EngineeringError("V2 test append must preserve exact provisional test bytes")
            return
        if request.replace_source and leaf.existing is not None:
            if (leaf.composition is not None or policy.is_protected(name) or not policy.matches(name, policy.source)
                    or not leaf.baseline.contains(name) or not request.expected.contains(name)
                    or not path.is_file() or content == path.read_bytes()
                    or self._outside(path.read_bytes().decode("utf-8"), leaf.existing) !=
                    self._outside(content.decode("utf-8"), leaf.existing)):
                raise EngineeringError("V2 existing edit exceeds approved method body authority")
            return
        if request.replace_source or request.replace_test:
            scope = policy.tests if request.replace_test else policy.source
            if (policy.is_protected(name) or not policy.matches(name, scope)
                    or leaf.baseline.contains(name) or not request.expected.contains(name)
                    or not path.is_file() or content == path.read_bytes()):
                raise EngineeringError("V2 refactor requires a changed, authorized new artifact")
            return
        scope = policy.tests if request.kind == V2ArtifactKind.TEST else policy.source
        if (policy.is_protected(name) or not policy.matches(name, scope)
                or path.exists() or request.expected.contains(name)):
            raise EngineeringError("V2 new artifact is unauthorized or already exists")

    def _outside(self, source: str, authority: V2ExistingSourceAuthority) -> str:
        tree = ast.parse(source)
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if len(classes) != 1 or classes[0].name != authority.class_name:
            raise EngineeringError("V2 existing edit class identity differs")
        methods = tuple(node for node in classes[0].body if isinstance(node, ast.FunctionDef)
                        and node.name in authority.methods)
        if not authority.methods or len(methods) != len(authority.methods) or {m.name for m in methods} != set(authority.methods):
            raise EngineeringError("V2 existing edit method identity differs")
        lines = source.splitlines(keepends=True)
        for method in reversed(methods):
            first, last = method.body[0], method.end_lineno
            if (method.decorator_list or method.name.startswith("_") or last is None
                    or first.lineno <= method.lineno or first.col_offset != 8):
                raise EngineeringError("V2 existing edit requires ordinary multiline public methods")
            lines[first.lineno - 1:last] = ["        pass\n"]
        return "".join(lines)
