import ast

from hephaestus.data_classes.reports.file_proposal import FileProposal


class TestAssertions:
    def preserve(self, before: FileProposal, after: FileProposal) -> bool:
        return self._witness(before) == self._witness(after)

    def _witness(self, proposal: FileProposal) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
        result = []
        for item in proposal.files:
            if item.content is None:
                continue
            for node in ast.walk(ast.parse(item.content)):
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    assertions = tuple(ast.dump(child.test) for child in ast.walk(node)
                                       if isinstance(child, ast.Assert))
                    result.append((item.path, node.name, assertions))
        return tuple(sorted(result))

    def preserve_uncontested(self, before: FileProposal,
                            revision: tuple[FileProposal, tuple[str, ...]]) -> bool:
        after, disputed = revision
        if not disputed or {file.path for file in before.files} != {file.path for file in after.files}:
            return False
        return self._uncontested(before, disputed) == self._uncontested(after, disputed)

    def _uncontested(self, proposal: FileProposal, disputed: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
        result = []
        for item in proposal.files:
            if item.content is None:
                continue
            tree = ast.parse(item.content)
            for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
                for method in (node for node in cls.body if isinstance(node, ast.FunctionDef)):
                    if f"{item.path}::{cls.name}::{method.name}" in disputed:
                        method.body = [ast.Pass()]
            result.append((item.path, ast.dump(tree)))
        return tuple(sorted(result))
