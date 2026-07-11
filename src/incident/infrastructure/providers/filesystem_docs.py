from datetime import datetime
from pathlib import Path

from incident.config import get_settings
from incident.infrastructure.providers.base import DocumentationProvider


class FilesystemDocumentationProvider(DocumentationProvider):
    def __init__(self, docs_path: str | None = None) -> None:
        self._path = Path(docs_path or get_settings().docs_path)

    async def list_documents(self, path: str | None = None) -> list[dict]:
        base = self._path / path if path else self._path
        if not base.exists():
            return []
        docs = []
        for f in base.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".md", ".txt", ".pdf", ".docx"):
                docs.append({"path": str(f.relative_to(self._path)), "name": f.name})
        return docs

    async def read_document(self, path: str) -> str:
        file_path = self._path / path
        return file_path.read_text(encoding="utf-8", errors="replace")
