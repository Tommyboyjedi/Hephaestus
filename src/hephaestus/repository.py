"""Git snapshot and candidate comparison boundary."""

import difflib
import shutil
from pathlib import Path

from .domain import EngineeringError
from .policy import safe_path
from .ports import Job, PreparedRepository
from .workspace import manifest, snapshot


class GitRepository:
    def prepare(self, job: Job) -> PreparedRepository:
        baseline, candidate = job.output / "baseline", job.output / "candidate"
        sha = snapshot(job.repository, job.revision, baseline)
        shutil.copytree(baseline, candidate)
        return PreparedRepository(baseline, candidate, sha)

    def diff(self, baseline: Path, candidate: Path) -> str:
        return candidate_diff(baseline, candidate)

    def authority(self, baseline: Path, paths: tuple[str, ...]) -> dict[str, str]:
        result: dict[str, str] = {}
        for name in paths:
            path = baseline / safe_path(name)
            if not path.is_file() or path.is_symlink():
                raise EngineeringError("Missing approved authority document: " + name)
            result[name] = path.read_text(encoding="utf-8")
        if sum(len(content) for content in result.values()) > 128_000:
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
    if len(result) > 400_000:
        raise EngineeringError("Candidate exceeds independent review context budget")
    return result
