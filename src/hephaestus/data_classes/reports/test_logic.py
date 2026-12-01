from dataclasses import dataclass

from hephaestus.data_classes.reports.test_case import TestCase


@dataclass(frozen=True)
class TestLogic:
    tests: tuple[TestCase, ...]
