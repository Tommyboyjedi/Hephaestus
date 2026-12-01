import ast
import shutil
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_compliance_finding_services import (
    V2ComplianceFindingServices,
)
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind


class V2ComplianceFindings:
    def __init__(self, services: V2ComplianceFindingServices) -> None:
        self.services = services

    def inspect(self, request: V2LeafRequest, test_only: bool) -> tuple[str, ...]:
        if test_only:
            tree = ast.parse((request.root / request.test_path).read_text(encoding="utf-8"))
            structural = (*self.services.syntax.inspect(tree, "test"),
                          *self.services.syntax.inspect_package(request.test_path, tree),
                          *self.services.syntax.inspect_mirror(request.test_path, (request.source_path,)))
        else:
            structural = self.services.compliance.inspect(request.root)
        return (*structural, *self.services.static.inspect(request, test_only))

    def preview(self, artifact: V2ArtifactRequest, change: FileChange) -> tuple[str, ...]:
        request = artifact.leaf
        with TemporaryDirectory(prefix="v2-refactor-", dir=request.journal.root) as directory:
            target = Path(directory) / "candidate"
            shutil.copytree(request.root, target)
            staged = replace(artifact, leaf=replace(request, root=target))
            self.services.writer.apply(staged, change)
            return self.inspect(staged.leaf, artifact.kind == V2ArtifactKind.TEST)
