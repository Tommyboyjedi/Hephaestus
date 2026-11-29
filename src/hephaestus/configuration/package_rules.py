from dataclasses import dataclass


@dataclass(frozen=True)
class PackageRules:
    categories: tuple[str, ...] = (
        "data_classes", "interfaces", "services", "controllers", "repositories",
        "adapters", "validators", "configuration", "factories", "enums", "exceptions", "entrypoints",
    )
    abstract_categories: tuple[str, ...] = (
        "data_classes", "interfaces", "configuration", "enums", "exceptions",
    )
    forbidden_packages: tuple[str, ...] = ("misc", "miscellaneous", "common", "helpers", "utils", "utilities")
