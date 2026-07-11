import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from incident.infrastructure.db.models import Embedding
from incident.infrastructure.db.repositories.document_repository import DocumentRepository
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.rag.ingestion.chunker import chunk_sections
from incident.rag.ingestion.parsers import parse_file


def format_citation(title: str, section: str | None, chunk_id: uuid.UUID | None = None) -> str:
    section_part = f"#{section}" if section else ""
    id_part = f"@{chunk_id}" if chunk_id else ""
    return f"[doc:{title}{section_part}{id_part}]"


class IngestionPipeline:
    def __init__(self, session: AsyncSession, embedder: EmbeddingProvider) -> None:
        self._repo = DocumentRepository(session)
        self._embedder = embedder
        self._session = session

    async def ingest(
        self,
        title: str,
        source_path: str,
        content: str | None = None,
        doc_type: str = "markdown",
        service_name: str | None = None,
        tags: list | None = None,
    ) -> uuid.UUID:
        text = content or ""
        content_hash = DocumentRepository.content_hash(text)
        existing = await self._repo.get_by_hash(content_hash)
        if existing:
            return existing.id

        doc = await self._repo.create(
            title=title,
            source_path=source_path,
            content=text,
            doc_type=doc_type,
            service_name=service_name,
            tags=tags,
        )

        sections = parse_file(source_path, text)
        chunks = chunk_sections(sections)
        if not chunks:
            chunks = [{"section": "Content", "content": text, "chunk_index": 0}]

        texts = [c["content"] for c in chunks]
        vectors = await self._embedder.embed(texts)

        for chunk_data, vector in zip(chunks, vectors):
            chunk = await self._repo.add_chunk(
                document_id=doc.id,
                chunk_index=chunk_data["chunk_index"],
                content=chunk_data["content"],
                section=chunk_data.get("section"),
                page_number=chunk_data.get("page_number"),
            )
            embedding = Embedding(
                chunk_id=chunk.id,
                model="embedding",
                vector=vector,
            )
            self._session.add(embedding)

        await self._session.flush()
        return doc.id
