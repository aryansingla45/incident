import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from incident.infrastructure.db.models import Document, DocumentChunk


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def content_hash(content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()

    async def get_by_hash(self, content_hash: str) -> Document | None:
        result = await self._session.execute(select(Document).where(Document.content_hash == content_hash))
        return result.scalar_one_or_none()

    async def create(
        self,
        title: str,
        source_path: str,
        content: str,
        doc_type: str,
        service_name: str | None = None,
        tags: list | None = None,
        metadata: dict | None = None,
    ) -> Document:
        doc = Document(
            title=title,
            source_path=source_path,
            content_hash=self.content_hash(content),
            doc_type=doc_type,
            service_name=service_name,
            tags=tags or [],
            metadata_=metadata or {},
        )
        self._session.add(doc)
        await self._session.flush()
        await self._session.refresh(doc)
        return doc

    async def get_by_id(self, document_id: uuid.UUID) -> Document | None:
        result = await self._session.execute(
            select(Document)
            .where(Document.id == document_id)
            .options(selectinload(Document.chunks))
        )
        return result.scalar_one_or_none()

    async def add_chunk(
        self,
        document_id: uuid.UUID,
        chunk_index: int,
        content: str,
        section: str | None = None,
        page_number: int | None = None,
    ) -> DocumentChunk:
        chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=chunk_index,
            content=content,
            section=section,
            page_number=page_number,
        )
        self._session.add(chunk)
        await self._session.flush()
        return chunk

    async def list_all(self, limit: int = 100) -> list[Document]:
        result = await self._session.execute(select(Document).limit(limit))
        return list(result.scalars().all())
