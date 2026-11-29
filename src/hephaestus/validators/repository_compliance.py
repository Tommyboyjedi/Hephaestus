import ast
from pathlib import Path

from hephaestus.interfaces.validation.syntax_port import SyntaxPort


class RepositoryCompliance:
    def __init__(self, syntax: SyntaxPort) -> None:
        self.syntax = syntax

    def inspect(self, root: Path) -> tuple[str, ...]:
        files = tuple(sorted(root.rglob("*.py")))
        names = tuple(path.relative_to(root).as_posix() for path in files)
        errors: list[str] = []
        for path, name in zip(files, names, strict=True):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeError) as error:
                errors.append(name + ": " + str(error))
                continue
            issues = (*self.syntax.inspect(tree),
                      *self.syntax.inspect_package(name, tree),
                      *self.syntax.inspect_mirror(name, names))
            errors.extend(name + ": " + issue for issue in issues)
        return tuple(errors)
