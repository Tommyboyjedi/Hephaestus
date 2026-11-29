from __future__ import annotations

import hashlib
from pathlib import Path

from hephaestus.data_classes.repository.file_digest import FileDigest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.exceptions.engineering_error import EngineeringError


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
