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
