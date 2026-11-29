from __future__ import annotations

from dataclasses import dataclass

from hephaestus.data_classes.repository.file_digest import FileDigest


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
