from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewCriteria:
    engineering_rules: tuple[str, ...] = tuple(f"ENG-{number:03d}" for number in range(1, 23))

    @property
    def names(self) -> frozenset[str]:
        return frozenset((*"SOLID", "polymorphism", "tests", *self.engineering_rules))
