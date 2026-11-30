from typing import Protocol

from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.verification.red_assessment import RedAssessment


class VerificationExecutionPort(Protocol):
    def verify(self, request: VerificationRequest) -> int: ...
    def verify_red(self, request: VerificationRequest) -> RedAssessment: ...
