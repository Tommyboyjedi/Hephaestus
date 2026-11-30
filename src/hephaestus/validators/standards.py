import ast
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.validation.contract_inspection_port import ContractInspectionPort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort


class Standards:
    def __init__(self, syntax: SyntaxPort, contracts: ContractInspectionPort) -> None:
        self.syntax = syntax
        self.contracts = contracts

    def prepare_design(self, root: Path, plan: ArchitectPlan) -> ArchitectPlan:
        return self.contracts.prepare(root, plan)

    def check_minimal(self, root: Path, paths: tuple[str, ...]) -> None:
        for name in paths:
            path = root / Policy.safe_path(name)
            if path.suffix != ".py" or not path.is_file():
                continue
            tree = ast.parse(path.read_text())
            issues = tuple(issue for issue in self.syntax.inspect(tree) if "ENG-001" in issue)
            if issues:
                raise EngineeringError(name + ": " + "; ".join(issues))

    def check_tests(self, request: StandardsRequest) -> None:
        self._syntax(request, "test")
        self._structure(request)

    def check_step(self, request: StandardsRequest) -> None:
        self._syntax(request)
        self._structure(request)

    def check(self, request: StandardsRequest) -> None:
        self._syntax(request)
        contracts = tuple(self.contracts.check(request.candidate, contract) for contract in request.contracts)
        indexed = {(c.implementation_file, c.implementation) for c in contracts}
        if len(indexed) != len(contracts):
            raise EngineeringError("Duplicate implementation contract")
        for name in request.changed:
            if not name.endswith(".py"):
                continue
            existing = self.contracts.classes(request.baseline, name)
            current = self.contracts.classes(request.candidate, name)
            for previous in existing.entries:
                node = current.get(previous.name)
                if self.contracts.protocol(previous) and (
                        node is None or ast.dump(previous) != ast.dump(node)):
                    raise EngineeringError("Existing Protocol changed: " + previous.name)
            for node in current.entries:
                old = existing.get(node.name)
                if old is not None and ast.dump(old) == ast.dump(node):
                    continue
                if (name + ":" + node.name in request.exceptions or
                        self.contracts.exempt(request.candidate, (name, node.name))):
                    continue
                if not self.contracts.protocol(node) and (name, node.name) not in indexed:
                    kind = "new" if old is None else "modified"
                    raise EngineeringError("Missing " + kind + " behavioural contract: " + node.name)

        self._structure(request)

    def _structure(self, request: StandardsRequest) -> None:
        source_paths = (*request.planned_source_paths, *(path.relative_to(request.candidate).as_posix()
                        for path in request.candidate.rglob('*.py')))
        for name in request.changed:
            if not name.endswith('.py'):
                continue
            tree = ast.parse((request.candidate / Policy.safe_path(name)).read_text())
            issues = (*self.syntax.inspect_package(name, tree),
                      *self.syntax.inspect_mirror(name, source_paths))
            if issues:
                raise EngineeringError(name + ': ' + '; '.join(issues))

    def _syntax(self, request: StandardsRequest, mode: str = "application") -> None:
        for name in request.changed:
            if not name.endswith(".py"):
                continue
            tree = ast.parse((request.candidate / Policy.safe_path(name)).read_text())
            issues = self.syntax.inspect(tree, mode)
            if issues:
                raise EngineeringError(name + ": " + "; ".join(issues))
