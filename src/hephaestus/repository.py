"""Git snapshot and candidate comparison boundary."""

import difflib
import io
import shutil
import subprocess
import tarfile
from pathlib import Path

from .domain import EngineeringError
from .policy import safe_path
from .ports import Job, PreparedRepository
from .workspace import manifest

MAX_AUTHORITY_CHARS = 128_000
MAX_DIFF_CHARS = 400_000


class GitRepository:
    def prepare(self, job: Job) -> PreparedRepository:
        baseline, candidate = job.output / "baseline", job.output / "candidate"
        sha = self._snapshot(job, baseline)
        shutil.copytree(baseline, candidate)
        return PreparedRepository(baseline, candidate, sha)

    def diff(self, baseline: Path, candidate: Path) -> str:
        return candidate_diff(baseline, candidate)

    def _snapshot(self, job: Job, destination: Path) -> str:
        repository, revision = job.repository, job.revision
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

    def authority(self, baseline: Path, paths: tuple[str, ...]) -> dict[str, str]:
        result: dict[str, str] = {}
        for name in paths:
            path = baseline / safe_path(name)
            if not path.is_file() or path.is_symlink():
                raise EngineeringError("Missing approved authority document: " + name)
            result[name] = path.read_text(encoding="utf-8")
        if sum(len(content) for content in result.values()) > MAX_AUTHORITY_CHARS:
            raise EngineeringError("Authority documents exceed context budget")
        return result


def candidate_diff(baseline: Path, candidate: Path) -> str:
    """Give the reviewer the actual delta, not the developer's summary."""
    before, after = manifest(baseline), manifest(candidate)
    sections: list[str] = []
    for name in sorted(before.keys() | after.keys()):
        if before.get(name) == after.get(name):
            continue
        old = (baseline / name).read_text(encoding="utf-8") if name in before else ""
        new = (candidate / name).read_text(encoding="utf-8") if name in after else ""
        sections.extend(difflib.unified_diff(
            old.splitlines(keepends=True), new.splitlines(keepends=True),
            fromfile="baseline/" + name, tofile="candidate/" + name))
    result = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                     for line in sections)
    if len(result) > MAX_DIFF_CHARS:
        raise EngineeringError("Candidate exceeds independent review context budget")
    return result
