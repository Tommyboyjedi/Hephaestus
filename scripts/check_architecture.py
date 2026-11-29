"""Run the production architecture gate via the composition root."""

from pathlib import Path

from hephaestus.factories.composition import Composition


class CheckArchitecture:
    @staticmethod
    def main() -> int:
        errors = Composition().audit(Path(__file__).resolve().parents[1])
        if errors:
            print("\n".join(errors))
            return 1
        print("Hephaestus architecture: all registered structural gates passed")
        return 0


if __name__ == "__main__":
    raise SystemExit(CheckArchitecture.main())
