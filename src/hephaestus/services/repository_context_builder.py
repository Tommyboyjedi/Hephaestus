import json
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.repository.authority_document import AuthorityDocument
from hephaestus.data_classes.repository.repository_context import RepositoryContext
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class RepositoryContextBuilder:
    def __init__(self, limits: EngineeringLimits, inventory: InventoryPort) -> None:
        self.limits = limits
        self.inventory = inventory

    def collect(self, root: Path) -> RepositoryContext:
        manifest = self.inventory.scan(root)
        if len(manifest.entries) > self.limits.repository_context_files:
            return RepositoryContext(False, "")
        documents: list[AuthorityDocument] = []
        size = 0
        for entry in manifest.entries:
            path = root / entry.path
            if path.stat().st_size > self.limits.repository_context_bytes - size:
                return RepositoryContext(False, "")
            try:
                content = path.read_bytes().decode("utf-8")
            except UnicodeError:
                return RepositoryContext(False, "")
            if "\x00" in content:
                return RepositoryContext(False, "")
            documents.append(AuthorityDocument(entry.path, content))
            size += len(content.encode("utf-8"))
        if self.inventory.scan(root) != manifest:
            raise EngineeringError("Repository context changed during collection")
        text = json.dumps([{"path": item.path, "content": item.content}
                           for item in documents], ensure_ascii=False)
        if len(text.encode("utf-8")) > self.limits.repository_context_bytes:
            return RepositoryContext(False, "")
        return RepositoryContext(True, text)
