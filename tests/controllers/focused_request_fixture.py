from dataclasses import replace
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.enums.role import Role
from hephaestus.factories.composition import Composition
from hephaestus.services.behaviour_hierarchy import BehaviourHierarchy
from hephaestus.services.behaviour_traceability import BehaviourTraceability
from tests.controllers.workflow_fixtures import WorkflowFixtures


class FocusedRequestFixture:
    def request(self, tmp_path: Path, limits: EngineeringLimits) -> RoleRequest:
        root = WorkflowFixtures.repository(tmp_path)
        output = tmp_path / "run"
        output.mkdir()
        composition = Composition(limits)
        policy = replace(WorkflowFixtures.job(root, output).policy, limits=limits)
        spec = BehaviourSpecification((
            Behaviour("BH-001", "existing Value", "read value", "value is 2", ("REQ-001",)),
            Behaviour("BH-002", "existing tests", "run tests", "existing behaviour preserved", ("REQ-002",)),
        ), ("REQ-003",))
        tree = BehaviourHierarchy().roots(spec, limits)
        task = "new value\nexisting tests\npreserve original test files\n"
        evidence = EvidenceContext(task, "fixture", policy.source, policy.tests, (), (),
            AuthorityDocuments(), phase="test_design", specification=spec,
            behaviour_tree=tree, active_behaviour=spec.behaviours[0],
            request_index=BehaviourTraceability().index(task))
        return RoleRequest(Role.TESTER, root, composition.journal_factory(output), evidence,
                           policy, composition.workspace_factory(root, policy))
