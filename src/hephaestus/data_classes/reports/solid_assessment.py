from dataclasses import dataclass


@dataclass(frozen=True)
class SolidAssessment:
    single_responsibility: bool
    open_closed: bool
    liskov: bool
    interface_segregation: bool
    dependency_inversion: bool

    @property
    def passed(self) -> bool:
        return all((self.single_responsibility, self.open_closed, self.liskov,
                    self.interface_segregation, self.dependency_inversion))
