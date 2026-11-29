"""Create an isolated committed smoke project; refuse to overwrite any existing path."""

import argparse
import shutil
import subprocess
from pathlib import Path


class DemoCommand:
    @staticmethod
    def main() -> None:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("destination", type=Path)
        target = parser.parse_args().destination.resolve()
        fixture = Path(__file__).resolve().parents[1] / "examples" / "smoke" / "project"
        shutil.copytree(fixture, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for args in (["init"], ["add", "."], ["-c", "user.name=Hephaestus Demo",
                     "-c", "user.email=demo@example.invalid", "commit", "-m", "Smoke baseline"]):
            subprocess.run(["git", *args], cwd=target, check=True)
        print(target)


if __name__ == "__main__":
    DemoCommand.main()
