from dataclasses import dataclass


@dataclass(frozen=True)
class Consultation:
    role: str
    question: str
    advice: str
