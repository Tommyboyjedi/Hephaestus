from dataclasses import replace

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_node import BehaviourNode
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.behaviour_tree import BehaviourTree
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class BehaviourHierarchy:
    def roots(self, specification: BehaviourSpecification, limits: EngineeringLimits) -> BehaviourTree:
        if not 0 < len(specification.behaviours) <= limits.behaviour_nodes:
            raise EngineeringError("Initial behaviour count exceeds bounds")
        if len({item.id for item in specification.behaviours}) != len(specification.behaviours):
            raise EngineeringError("Duplicate root behaviour identity")
        return BehaviourTree(tuple(BehaviourNode(item) for item in specification.behaviours))

    def prepare(self, request: RoleRequest, failure: RoleFailure) -> RoleRequest:
        self._target(request)
        evidence = replace(request.evidence, phase="behaviour_split", subdivision_failure=failure,
                           report_correction="", rejected_report=None, missing_trace_ids=(), prior_rejections=0)
        return replace(request, role=Role.SPECIFICATOR, evidence=evidence)

    def expand(self, request: RoleRequest, proposal: BehaviourSpecification) -> BehaviourSubdivision:
        tree, parent = self._target(request)
        failure = request.evidence.subdivision_failure
        if failure is None or request.role != Role.SPECIFICATOR or request.evidence.phase != "behaviour_split":
            raise EngineeringError("Subdivision requires a controller-authorized Specificator commission")
        limits, focus = request.policy.limits, parent.behaviour
        if len(tree.nodes) + len(proposal.behaviours) > limits.behaviour_nodes:
            raise EngineeringError("Behaviour subdivision budget exhausted")
        self._validate_children(parent, (proposal, limits))
        children = tuple(BehaviourNode(replace(child, id=f"{focus.id}.{index}"),
            focus.id, parent.depth + 1) for index, child in enumerate(proposal.behaviours, 1))
        identifiers = tuple(node.behaviour.id for node in children)
        if set(identifiers) & {node.behaviour.id for node in tree.nodes}:
            raise EngineeringError("Subdivision would duplicate an existing identity")
        expanded = BehaviourTree((*(
            replace(node, child_ids=identifiers, subdivision_failure=failure) if node == parent else node for node in tree.nodes), *children))
        return BehaviourSubdivision(focus.id, identifiers, expanded, failure)

    def _target(self, request: RoleRequest) -> tuple[BehaviourTree, BehaviourNode]:
        tree, focus = request.evidence.behaviour_tree, request.evidence.active_behaviour
        if tree is None or focus is None:
            raise EngineeringError("Subdivision requires a controller-selected behaviour")
        parent = next((node for node in tree.nodes if node.behaviour == focus), None)
        if parent is None or parent.child_ids:
            raise EngineeringError("Subdivision requires an existing leaf")
        limits = request.policy.limits
        if parent.depth >= limits.behaviour_split_depth or len(tree.nodes) + 2 > limits.behaviour_nodes:
            raise EngineeringError("Behaviour subdivision budget exhausted")
        return tree, parent

    def _validate_children(self, parent: BehaviourNode,
                           submission: tuple[BehaviourSpecification, EngineeringLimits]) -> None:
        proposal, limits = submission
        children = proposal.behaviours
        if not 2 <= len(children) <= limits.behaviour_split_children or proposal.constraint_refs:
            raise EngineeringError("Subdivision needs distinct children and cannot redefine constraints")
        if tuple(item.id for item in children) != tuple(f"BH-{i:03d}" for i in range(1, len(children) + 1)):
            raise EngineeringError("Child proposal IDs must be local and sequential")
        parent_refs = set(parent.behaviour.request_refs)
        covered = {ref for child in children for ref in child.request_refs}
        if covered != parent_refs or any(not child.request_refs or len(set(child.request_refs)) != len(child.request_refs)
                                         for child in children):
            raise EngineeringError("Children must preserve exactly the parent request references; allowed: "
                                   + ", ".join(sorted(parent_refs)) + "; foreign: "
                                   + ", ".join(sorted(covered - parent_refs)) + "; missing: "
                                   + ", ".join(sorted(parent_refs - covered))
                                   + "; each child needs nonempty unique references")
        scenarios = [self._scenario(child) for child in children]
        if (any(not all(scenario) for scenario in scenarios) or len(set(scenarios)) != len(scenarios)
                or self._scenario(parent.behaviour) in scenarios):
            raise EngineeringError("Children must be distinct and cannot simply restate the parent")

    def _scenario(self, behaviour: Behaviour) -> tuple[str, str, str]:
        return (" ".join(behaviour.given.casefold().split()), " ".join(behaviour.when.casefold().split()),
                " ".join(behaviour.then.casefold().split()))
