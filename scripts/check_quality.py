"""Execute the same mandatory verification commands used for target acceptance."""

import subprocess
from pathlib import Path

from hephaestus.factories.composition import Composition


class CheckQuality:
    @staticmethod
    def main() -> int:
        root = Path(__file__).resolve().parents[1]
        failed = False
        for command in Composition().quality_commands(root):
            print("Mandatory quality: " + " ".join(command), flush=True)
            result = subprocess.run(command, cwd=root, check=False)
            failed |= result.returncode != 0
        return int(failed)


if __name__ == "__main__":
    raise SystemExit(CheckQuality.main())
