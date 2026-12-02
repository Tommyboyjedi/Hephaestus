import io
import subprocess
import tarfile
from pathlib import Path

from hephaestus.exceptions.engineering_error import EngineeringError


class V2SmokePin:
    def pin(self, checkout: Path, revision: str) -> tuple[str, str]:
        actual = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        tree = subprocess.check_output(("git", "rev-parse", "HEAD:examples/smoke"),
                                       cwd=checkout, text=True).strip()
        if revision != actual or tree != "9d00fba71b5ce7ae4add3b5efae20208dea12efc":
            raise EngineeringError("V2 smoke requires exact revision and original fixture tree")
        return actual, tree

    def export(self, checkout: Path, target: tuple[str, Path]) -> None:
        tree, destination = target
        archive = subprocess.run(("git", "archive", tree), cwd=checkout, check=True, capture_output=True)
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as fixture:
            fixture.extractall(destination, filter="data")
