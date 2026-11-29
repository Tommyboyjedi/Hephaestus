from dataclasses import dataclass

from hephaestus.interfaces.validation.boundary_port import BoundaryPort
from hephaestus.interfaces.validation.package_port import PackagePort


@dataclass(frozen=True)
class SyntaxServices:
    boundaries: BoundaryPort
    packages: PackagePort
