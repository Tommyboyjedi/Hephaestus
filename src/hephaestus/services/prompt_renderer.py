import json
from dataclasses import asdict

from hephaestus.configuration.engineering_checklist import EngineeringChecklist
from hephaestus.configuration.intake_prompt import IntakePrompt
from hephaestus.configuration.normalization_prompt import NormalizationPrompt
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.configuration.recovery_prompt import RecoveryPrompt
from hephaestus.configuration.review_claim_prompt import ReviewClaimPrompt
from hephaestus.configuration.specification_prompt import SpecificationPrompt
from hephaestus.configuration.staged_prompt import StagedPrompt
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.subdivision_commission import SubdivisionCommission
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class PromptRenderer:
    def __init__(self, text: PromptText) -> None:
        self.text = text

    def system_prompt(self, role: Role, phase: str) -> str:
        if role == Role.SPECIFICATOR:
            return SpecificationPrompt().split if phase == "behaviour_split" else SpecificationPrompt().text
        if phase in StagedPrompt.phases:
            return StagedPrompt().authority + "\n\n" + StagedPrompt.phases[phase]
        mode = self.text.ADVISORY if phase == "consultation" else ""
        if phase.startswith("normalization_"):
            mode = NormalizationPrompt().text
        recovery = RecoveryPrompt()
        intake = IntakePrompt()
        modes = {"intake_review": intake.review,
                 "design": recovery.planning, "recovery_diagnosis": recovery.diagnosis,
                 "recovery_design": recovery.planning + "\n" + recovery.replan,
                 "recovery_test_design": recovery.tests, "implementation_step": recovery.implementation,
                 "recovery_preflight": recovery.preflight}
        mode = modes.get(phase, mode)
        claims = ReviewClaimPrompt().text if role == Role.REVIEWER and phase not in (
            "consultation", "recovery_diagnosis") else ""
        if role == Role.REVIEWER and phase in ("preflight", "recovery_preflight"):
            claims += "\n\n" + ReviewClaimPrompt().preflight
        if role == Role.REVIEWER and phase == "final_review":
            claims += "\n\n" + ReviewClaimPrompt().final_review
        trace = SpecificationPrompt().downstream if phase in (
            "design", "test_design", "recovery_test_design", "recovery_design", "implementation",
            "implementation_step", "preflight", "recovery_preflight", "test_review", "final_review") else ""
        checklist = EngineeringChecklist()
        return "\n\n".join((self.text.COMMON, checklist.text, self.text.ROLES[role],
                             checklist.focus[role], mode, claims, trace))

    def render(self, role: Role, evidence: EvidenceContext) -> str:
        if role == Role.SPECIFICATOR and evidence.phase == "behaviour_split":
            return self._subdivision(evidence)
        if evidence.phase in StagedPrompt.phases:
            return self._staged(role, evidence)
        instruction = ""
        if role == Role.ARCHITECT and evidence.commissioned_source_paths:
            instruction = ("\n\nFIXED IMPLEMENTATION SCOPE (controller-owned): "
                           + json.dumps(evidence.commissioned_source_paths)
                           + ". Omit the source_paths key from the design report. "
                           "Do not omit design, contracts, invariants or acceptance. "
                           "For historical unfocused assignments only, any optional steps must stay within these paths. "
                           "Escalate if the fixed scope cannot satisfy the requirements.")
        if evidence.active_behaviour is not None and evidence.phase != "behaviour_split":
            instruction += ("\n\nFOCUSED COMMISSION: Perform only active_behaviour; retain the full original "
                            "task, constraints, architecture and tree as context. For this commission, trace only "
                            "the active behaviour ID, not every root or sibling. Do not redefine or split it.")
        if evidence.active_behaviour is not None and evidence.phase == "design":
            instruction += ("\n\nDesign only the commissioned behaviour, reuse accumulated architecture "
                            "and existing contracts; never return optional implementation steps. "
                            "Preserve all existing registry bindings and exceptions.")
        if evidence.parent_closure:
            instruction += ("\n\nPARENT CLOSURE: independently assess the original parent against the combined "
                            "children, their actual test results and the recorded subdivision failure. "
                            "Do not approve merely because child IDs are complete.")
        if evidence.already_satisfied and evidence.phase == "preflight":
            instruction += ("\n\nALREADY SATISFIED: all selected independent tests actually ran and passed "
                            "before implementation. Independently confirm the oracle and existing implementation; "
                            "no Developer will be commissioned for an already-satisfied behaviour.")
        if evidence.active_behaviour is not None and evidence.phase == "test_design":
            instruction += ("\n\nFOCUSED TESTS: propose only independent test methods for this behaviour. "
                            "For a new test file already created by this campaign, preserve every existing byte "
                            "and append new undecorated test methods inside its existing test class. "
                            "Never edit original repository tests. Use local imports inside new methods when necessary.")
        if evidence.missing_trace_ids:
            instruction += "\n\n" + SpecificationPrompt().repair + "\nRequired additions: " + json.dumps(
                evidence.missing_trace_ids)
        return self.system_prompt(role, evidence.phase) + (
            "\n\nAssignment evidence:\n" + json.dumps(asdict(evidence), indent=2, ensure_ascii=False)) + instruction

    def _subdivision(self, evidence: EvidenceContext) -> str:
        parent, specification, failure = evidence.active_behaviour, evidence.specification, evidence.subdivision_failure
        if parent is None or specification is None or failure is None:
            raise EngineeringError("Missing controller-owned subdivision evidence")
        spans = tuple(span for span in evidence.request_index if span.id in parent.request_refs)
        constraints = tuple(span for span in evidence.request_index if span.id in specification.constraint_refs)
        if ({span.id for span in spans} != set(parent.request_refs)
                or {span.id for span in constraints} != set(specification.constraint_refs)):
            raise EngineeringError("Subdivision request spans are not grounded in the frozen request")
        commission = SubdivisionCommission(parent, spans, constraints, evidence.approved_project_policy,
                                           failure, evidence.feedback, evidence.report_correction)
        return self.system_prompt(Role.SPECIFICATOR, "behaviour_split") + (
            "\n\nAssignment evidence:\n" + json.dumps(asdict(commission), indent=2, ensure_ascii=False))

    def _staged(self, role: Role, evidence: EvidenceContext) -> str:
        fields = ("task", "revision", "phase", "active_behaviour", "architecture", "source_scope",
                  "test_scope", "immutable", "approved_exceptions", "approved_project_policy",
                  "approved_source_paths", "report_correction", "prior_rejections", "rejected_report",
                  "missing_trace_ids", "test_selectors", "red_gate", "red_evidence", "feedback",
                  "refactor_target", "provisional_tests", "oracle_assessment", "rejected_tests",
                  "test_dispute", "disputed_selectors", "green_assessment", "already_satisfied",
                  "request_index", "consultations", "verification_logs", "oracle_facts")
        handover = {key: value for key, value in asdict(evidence).items() if key in fields}
        instruction = self.system_prompt(role, evidence.phase)
        if evidence.missing_trace_ids:
            instruction += "\n" + SpecificationPrompt().repair
        return instruction + "\n\nAssignment evidence:\n" + json.dumps(handover, ensure_ascii=False)
