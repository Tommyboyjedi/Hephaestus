from pathlib import Path

from hephaestus.configuration.verification_requirements import VerificationRequirements


class QualityPlan:
    def __init__(self, requirements: VerificationRequirements) -> None:
        self.requirements = requirements

    def commands(self, root: Path) -> tuple[tuple[str, ...], ...]:
        sources = tuple(path.name for path in sorted(root.iterdir()) if path.is_dir()
                        and path.name not in ("tests", "scripts", "examples")
                        and not path.name.startswith(".") and any(path.rglob("*.py")))
        # Explicit relative paths prevent directory names being interpreted as options.
        typing = tuple("./" + name for name in sources)
        if (root / "scripts").is_dir():
            typing = (*typing, "./scripts")
        directories = {path.parent.relative_to(root).as_posix() for name in sources
                       for path in (root / name).rglob("*.py")}
        coverage = tuple("--cov=" + name for name in sorted({*sources, *directories}))
        if not sources:
            return (self.requirements.lint, self.requirements.secrets)
        return (self.requirements.lint, (*self.requirements.typing, *typing),
                (*self.requirements.tests, *coverage,
                 "--cov-fail-under=" + str(self.requirements.minimum_coverage), "tests"),
                self.requirements.secrets)
