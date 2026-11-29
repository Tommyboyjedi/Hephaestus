from __future__ import annotations

from dataclasses import dataclass

from hephaestus.data_classes.repository.authority_document import AuthorityDocument


@dataclass(frozen=True)
class AuthorityDocuments:
    entries: tuple[AuthorityDocument, ...] = ()
