from enum import StrEnum


class ClaimKind(StrEnum):
    SEMANTIC = "semantic"
    MISSING_BINDING = "missing_binding"
    MISSING_FILE = "missing_file"
    NOMINAL_REQUIRED = "nominal_inheritance_required"
    FACTORY_PROHIBITED = "factory_construction_prohibited"
    AUDIT_DISCREPANCY = "audit_discrepancy"
