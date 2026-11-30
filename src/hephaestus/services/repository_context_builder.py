import hashlib
import json
from dataclasses import replace
from pathlib import Path

from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.data_classes.repository.indexed_file import IndexedFile
from hephaestus.data_classes.repository.repository_context import RepositoryContext
from hephaestus.exceptions.engineering_error import EngineeringError


class RepositoryContextBuilder:
    def __init__(self, settings: ContextSettings) -> None:
        self.settings = settings

    def collect(self, root: Path, hint: str) -> RepositoryContext:
        manifest = self.settings.inventory.scan(root)
        entries = self.settings.index.build(root, manifest)
        ranked = self.settings.index.rank(entries, hint)
        matched = {item.path for item in ranked}
        ranked = (*ranked, *(item for item in entries if item.path not in matched))
        ranked = tuple(sorted(ranked, key=lambda item: (
            item.path != "architecture.json", item.path.endswith("/__init__.py"))))
        context = RepositoryContext(root, manifest, entries)
        context = self._catalogue(context, ranked[:self.settings.limits.context_search_results])
        pages = tuple(ContextRequest(path=item.path) for item in ranked if item.textual and item.characters)
        return self._prefetch(context, pages[:self.settings.limits.context_initial_pages])

    def expand(self, context: RepositoryContext, request: ContextRequest) -> RepositoryContext:
        if context.requests >= self.settings.limits.context_requests:
            raise EngineeringError("Repository retrieval request budget exhausted")
        context = self._search(context, request.search) if request.search else self._read(context, request)
        return replace(context, requests=context.requests + 1)

    def _search(self, context: RepositoryContext, search: str) -> RepositoryContext:
        query = " ".join(search.lower().split())
        if not query or len(query) > 256 or query in context.searches:
            raise EngineeringError("Repeated or invalid repository search")
        ranked = self.settings.index.rank(context.entries, search)
        unseen = tuple(item for item in ranked if item.path not in context.catalogued)
        matches = self.settings.index.rank_pages(context.entries, search)
        pages = tuple(item for item in matches if (item.path, item.offset) not in context.delivered)
        summary = json.dumps({"search": search, "matching_files": len(ranked),
                              "new_page_matches": len(pages)}, ensure_ascii=False)
        context = replace(context, text=self._append(context, summary), searches=(*context.searches, query))
        context = self._catalogue(context, unseen[:self.settings.limits.context_search_results])
        return self._prefetch(context, pages[:self.settings.limits.context_search_pages])

    def _prefetch(self, context: RepositoryContext, pages: tuple[ContextRequest, ...]) -> RepositoryContext:
        for page in pages:
            try:
                context = self._read(context, page)
            except EngineeringError as error:
                if str(error) != "Repository context byte budget exhausted":
                    raise
                break
        return context

    def _catalogue(self, context: RepositoryContext, entries: tuple[IndexedFile, ...]) -> RepositoryContext:
        text = json.dumps({"catalogue": [{"path": item.path, "symbols": item.symbols[:32],
                            "characters": item.characters, "textual": item.textual} for item in entries],
                           "repository_file_count": len(context.entries),
                           "page_characters": self.settings.limits.context_page_chars,
                           "maximum_retrieval_requests": self.settings.limits.context_requests,
                           "unlisted_files": len(context.entries) - len(context.catalogued) - len(entries)},
                          ensure_ascii=False)
        return replace(context, text=self._append(context, text),
                       catalogued=(*context.catalogued, *(item.path for item in entries)))

    def _read(self, context: RepositoryContext, request: ContextRequest) -> RepositoryContext:
        key = (request.path, request.offset)
        width = self.settings.limits.context_page_chars
        entry = next((item for item in context.entries if item.path == request.path), None)
        if entry is None or not entry.textual or request.offset < 0 or request.offset % width:
            raise EngineeringError("Unknown, nontext or unaligned repository page")
        if key in context.delivered or request.offset >= max(1, entry.characters):
            raise EngineeringError("Repeated or out-of-range repository page")
        path = context.root / entry.path
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise EngineeringError("Repository page path changed")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != context.manifest.get(entry.path):
            raise EngineeringError("Repository page changed after indexing")
        content = raw.decode("utf-8")
        end = min(request.offset + width, len(content))
        text = json.dumps({"path": entry.path, "offset": request.offset, "end": end,
                           "next_offset": end if end < len(content) else None,
                           "content": content[request.offset:end]}, ensure_ascii=False)
        return replace(context, text=self._append(context, text),
                       delivered=(*context.delivered, key))

    def _append(self, context: RepositoryContext, text: str) -> str:
        combined = context.text + "\n" + text
        if len(combined.encode("utf-8")) > self.settings.limits.repository_context_bytes:
            raise EngineeringError("Repository context byte budget exhausted")
        return combined
