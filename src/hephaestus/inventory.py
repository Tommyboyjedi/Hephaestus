"""Typed file manifests and repository content hashing."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .domain import EngineeringError


@dataclass(frozen=True)
class FileDigest:
    path: str
    digest: str


@dataclass(frozen=True)
class Manifest:
    entries: tuple[FileDigest, ...]

    def get(self, name: str) -> str | None:
        return next((entry.digest for entry in self.entries if entry.path == name), None)

    def contains(self, name: str) -> bool:
        return self.get(name) is not None

    def includes(self, original: Manifest) -> bool:
        current = {item.path: item.digest for item in self.entries}
        return all(current.get(item.path) == item.digest for item in original.entries)


@dataclass(frozen=True)
class AuthorityDocument:
    path: str
    content: str


@dataclass(frozen=True)
class AuthorityDocuments:
    entries: tuple[AuthorityDocument, ...] = ()


class InventoryPort(Protocol):
    def scan(self, root: Path) -> Manifest: ...


class FileInventory:
    def scan(self, root: Path) -> Manifest:
        entries: list[FileDigest] = []
        for path in sorted(root.rglob("*")):
            if path.is_symlink() or not (path.is_dir() or path.is_file()):
                raise EngineeringError("Nonregular candidate path: " + str(path))
            if path.is_file():
                entries.append(FileDigest(path.relative_to(root).as_posix(),
                                          hashlib.sha256(path.read_bytes()).hexdigest()))
        return Manifest(tuple(entries))
