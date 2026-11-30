import ast
import hashlib
import re
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.file_digest import FileDigest
from hephaestus.data_classes.repository.indexed_file import IndexedFile
from hephaestus.data_classes.repository.indexed_page import IndexedPage
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.exceptions.engineering_error import EngineeringError


class RepositoryIndex:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def build(self, root: Path, manifest: Manifest) -> tuple[IndexedFile, ...]:
        return tuple(self._entry(root, entry) for entry in manifest.entries)

    def rank(self, entries: tuple[IndexedFile, ...], query: str) -> tuple[IndexedFile, ...]:
        terms = self._terms(query)
        scores = {entry.path: 3 * len(self._terms(entry.path) & terms) +
                  len(entry.terms & terms) for entry in entries}
        return tuple(sorted((entry for entry in entries if not terms or scores[entry.path]), key=lambda entry: (
            -scores[entry.path], entry.path.endswith("/__init__.py"), entry.path)))

    def rank_pages(self, entries: tuple[IndexedFile, ...], query: str) -> tuple[ContextRequest, ...]:
        terms = self._terms(query)
        ranked: list[tuple[int, str, int]] = []
        for entry in entries:
            path_score = len(self._terms(entry.path) & terms)
            for page in entry.pages:
                score = len(page.terms & terms)
                if score or (page.offset == 0 and path_score):
                    ranked.append((-(score + 3 * path_score), entry.path, page.offset))
        return tuple(ContextRequest(path=path, offset=offset) for _, path, offset in sorted(ranked))

    def _entry(self, root: Path, entry: FileDigest) -> IndexedFile:
        path = root / entry.path
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry.digest:
            raise EngineeringError("Repository changed while indexing: " + entry.path)
        try:
            content = raw.decode("utf-8")
        except UnicodeError:
            return IndexedFile(entry.path, self._terms(entry.path), (), 0, False)
        if "\x00" in content:
            return IndexedFile(entry.path, self._terms(entry.path), (), 0, False)
        width = self.limits.context_page_chars
        pages = tuple(IndexedPage(offset, self._terms(content[offset:offset + width]))
                      for offset in range(0, len(content), width))
        return IndexedFile(entry.path, self._terms(entry.path + " " + content),
                           self._symbols(entry.path, content), len(content), True, pages)

    def _symbols(self, path: str, content: str) -> tuple[str, ...]:
        if not path.endswith(".py"):
            return ()
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return ()
        names = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                names.append(node.name)
            elif isinstance(node, ast.ImportFrom):
                names.append((node.module or "") + ":" + ",".join(item.name for item in node.names))
            elif isinstance(node, ast.Import):
                names.extend(item.name for item in node.names)
        return tuple(dict.fromkeys(names))

    def _terms(self, text: str) -> frozenset[str]:
        separated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
        return frozenset(re.findall(r"[a-z0-9]{2,}", separated.lower())) | frozenset(
            re.findall(r"[a-z0-9]{2,}", text.lower()))
