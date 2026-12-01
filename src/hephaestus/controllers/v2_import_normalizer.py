import ast
import json
import shutil
from dataclasses import asdict, replace
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.engineering.v2_import_normalization_request import (
    V2ImportNormalizationRequest,
)
from hephaestus.data_classes.engineering.v2_import_normalization_services import (
    V2ImportNormalizationServices,
)
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2ImportNormalizer:
    def __init__(self, services: V2ImportNormalizationServices) -> None:
        self.services = services

    def normalize(self, request: V2ImportNormalizationRequest) -> V2RenderedTests:
        artifact, rendered = request.artifact, request.rendered
        leaf, change = artifact.leaf, rendered.file
        if (artifact.kind != V2ArtifactKind.TEST or change.path != leaf.test_path
                or change.content is None or artifact.replace_test
                or self.services.inventory.scan(leaf.root) != artifact.expected):
            raise EngineeringError("V2 import normalization requires an authorized provisional test")
        previous = (leaf.root / leaf.test_path).read_text(encoding="utf-8") if artifact.append_test else ""
        commands = self.services.quality.commands(leaf.root)
        lint = tuple(command for command in commands if command[:3] == ("python", "-m", "ruff"))
        if len(lint) != 1 or lint[0][-1] != ".":
            raise EngineeringError("V2 import normalization requires mandatory Ruff settings")
        command = (*lint[0][:-1], "--select", "I001", "--fix-only", "--no-cache", "./" + leaf.test_path)
        with TemporaryDirectory(prefix="v2-imports-", dir=leaf.journal.root) as directory:
            target = Path(directory) / "candidate"
            shutil.copytree(leaf.root, target)
            staged = replace(artifact, leaf=replace(leaf, root=target))
            self.services.writer.apply(staged, change)
            before = self.services.inventory.scan(target)
            result = self.services.verifier.execute(command, target)
            after = self.services.inventory.scan(target)
            retained = Manifest(tuple(item for item in before.entries if item.path != change.path))
            observed = Manifest(tuple(item for item in after.entries if item.path != change.path))
            revised = (target / change.path).read_text(encoding="utf-8")
            leaf.journal.record("v2-import-normalization", json.dumps({
                "candidate": artifact.expected.fingerprint, "before": before.fingerprint,
                "after": after.fingerprint, "command": command, "result": asdict(result)}))
            if result.code or retained != observed:
                raise EngineeringError("V2 import normalization changed uncommissioned files or failed")
        if (self.services.inventory.scan(leaf.root) != artifact.expected
                or not revised.startswith(previous) or len(revised.encode()) > leaf.policy.limits.file_bytes
                or self._shape(revised) != self._shape(change.content)):
            raise EngineeringError("V2 import normalization changed protected test structure or bytes")
        return replace(rendered, file=replace(change, content=revised))

    def _shape(self, source: str) -> str:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                body = []
                for imports, group in groupby(node.body, self._import):
                    items = list(group)
                    body.extend(sorted(items, key=ast.dump) if imports else items)
                node.body = body
        return ast.dump(tree)

    def _import(self, node: ast.stmt) -> bool:
        return isinstance(node, (ast.Import, ast.ImportFrom))
