import ast
import json
from dataclasses import asdict

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_normalization_repair_services import (
    V2NormalizationRepairServices,
)
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2NormalizationRepair:
    def __init__(self, services: V2NormalizationRepairServices) -> None:
        self.services = services

    def repair(self, request: V2CampaignRequest) -> FileChange:
        approval = request.normalization_approval
        if approval is None:
            raise EngineeringError("V2 normalization repair requires explicit approval")
        target = approval.target
        relative, package = request.policy.safe_path(target.path), request.policy.safe_path(request.package_root)
        if not relative.is_relative_to(package) or len(target.authority.methods) != 1:
            raise EngineeringError("V2 normalization requires one authorized existing method")
        module = ".".join(relative.relative_to(package).with_suffix("").parts)
        identity = module + "." + target.authority.class_name
        design = self.services.design.compile(V2DesignRequest(
            request.root, request.policy, request.baseline, request.package_root, (target.path,), target.path,
            V2BindingChoice(identity, target.authority.class_name), existing=target.authority))
        source = design.deferred_scaffold.content or ""
        method = next((node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)
                       and node.name == target.authority.methods[0]), None)
        if (method is None or not target.finding.startswith(module + ": ENG-006 ")
                or target.finding.removeprefix(module + ": ") not in self.services.syntax.inspect(method)):
            raise EngineeringError("V2 normalization finding is not in the approved method")
        facts = (("purpose", "Preserve existing behavior exactly; no feature work"),
                 ("selected_finding", target.finding), ("approved_source", source),
                 ("approved_methods", json.dumps(target.authority.methods)),
                 ("original_test_evidence", json.dumps(asdict(approval.need.original_tests))))
        decision = self.services.reasoning.decide(V2Commission(V2ReasoningKind.NORMALIZATION_REPAIR, None, facts))
        if not isinstance(decision, V2ImplementationDecision):
            raise EngineeringError("V2 normalization repair returned foreign decision")
        return self.services.implementation.compile(V2ImplementationRequest(design, decision.methods))
