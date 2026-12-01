from hephaestus.data_classes.reports.advice import Advice
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_subdivision import BehaviourSubdivision
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.rejected_report import RejectedReport
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_logic import TestLogic
from hephaestus.data_classes.reports.trace_correction import TraceCorrection

type RoleResponse = BehaviourSpecification | ArchitectPlan | FileProposal | Review | TestAssessment | Advice | Escalation | RecoveryDiagnosis | ContextRequest | TraceCorrection | BehaviourSubdivision | RejectedReport | TestLogic | OracleDecision
