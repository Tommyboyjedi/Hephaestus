import difflib
import io
import shutil
import subprocess
import tarfile
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.repository.authority_document import AuthorityDocument
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.data_classes.repository.prepared_repository import PreparedRepository
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class GitRepository:
    def __init__(self, limits: EngineeringLimits, inventory: InventoryPort) -> None:
        self.limits = limits
        self.inventory = inventory

    def prepare(self, job: Job) -> PreparedRepository:
        baseline, candidate = job.output / "baseline", job.output / "candidate"
        sha = self._snapshot(job, baseline)
        shutil.copytree(baseline, candidate)
        return PreparedRepository(baseline, candidate, sha)

    def diff(self, baseline: Path, candidate: Path) -> str:
        return self._diff(baseline, candidate)

    def _snapshot(self, job: Job, destination: Path) -> str:
        repository, revision = job.repository, job.revision
        sha = subprocess.check_output(
            ["git", "-C", str(repository), "rev-parse", "--verify", "--end-of-options",
             revision + "^{commit}"], text=True).strip()
        archive = subprocess.check_output(["git", "-C", str(repository), "archive", sha])
        destination.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                Policy.safe_path(member.name.rstrip("/"))
                if not (member.isfile() or member.isdir()):
                    raise EngineeringError("Nonregular tracked entry: " + member.name)
            tar.extractall(destination, filter="data")
        return sha

    def authority(self, baseline: Path, paths: tuple[str, ...]) -> AuthorityDocuments:
        result: list[AuthorityDocument] = []
        for name in paths:
            path = baseline / Policy.safe_path(name)
            if not path.is_file() or path.is_symlink():
                raise EngineeringError("Missing approved authority document: " + name)
            result.append(AuthorityDocument(name, path.read_text(encoding="utf-8")))
        if sum(len(item.content) for item in result) > self.limits.authority_chars:
            raise EngineeringError("Authority documents exceed context budget")
        return AuthorityDocuments(tuple(result))


    def _diff(self, baseline: Path, candidate: Path) -> str:
        """Give the reviewer the actual delta, not the developer's summary."""
        before, after = self.inventory.scan(baseline), self.inventory.scan(candidate)
        sections: list[str] = []
        for name in sorted({item.path for item in (*before.entries, *after.entries)}):
            if before.get(name) == after.get(name):
                continue
            old = (baseline / name).read_text(encoding="utf-8") if before.contains(name) else ""
            new = (candidate / name).read_text(encoding="utf-8") if after.contains(name) else ""
            sections.extend(difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True),
                fromfile="baseline/" + name, tofile="candidate/" + name))
        result = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                         for line in sections)
        if len(result) > self.limits.diff_chars:
            raise EngineeringError("Candidate exceeds independent review context budget")
        return result
