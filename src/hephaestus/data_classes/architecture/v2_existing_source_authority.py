from dataclasses import dataclass


@dataclass(frozen=True)
class V2ExistingSourceAuthority:
    """Operator-approved class identity and public method body authority."""

    class_name: str
    methods: tuple[str, ...]
