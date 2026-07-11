import asyncio
import uuid

from incident.application.document_service import DocumentService
from incident.application.investigation_service import InvestigationService
from incident.domain.rag import IngestDocumentRequest
from incident.infrastructure.db.session import async_session_factory
from incident.infrastructure.factory import create_embedding_provider, create_llm_provider
from incident.infrastructure.providers.registry import get_provider_registry
from incident.workers.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_investigation_task(self, incident_id: str) -> dict:
    return asyncio.run(_run_investigation(incident_id))


async def _run_investigation(incident_id: str) -> dict:
    async with async_session_factory() as session:
        service = InvestigationService(
            session,
            get_provider_registry(),
            create_llm_provider(),
            create_embedding_provider(),
        )
        result = await service.run(uuid.UUID(incident_id))
        await session.commit()
        return {
            "incident_id": incident_id,
            "status": "completed",
            "steps": list(result.get("agent_outputs", {}).keys()),
        }


@celery_app.task(bind=True, max_retries=3)
def ingest_document_task(
    self, title: str, source_path: str, content: str, service_name: str | None = None
) -> str:
    return asyncio.run(_ingest_document(title, source_path, content, service_name))


async def _ingest_document(
    title: str, source_path: str, content: str, service_name: str | None
) -> str:
    async with async_session_factory() as session:
        service = DocumentService(session, create_embedding_provider())
        doc_id = await service.ingest(
            IngestDocumentRequest(
                title=title,
                source_path=source_path,
                content=content,
                service_name=service_name,
            )
        )
        await session.commit()
        return str(doc_id)


@celery_app.task(bind=True, max_retries=3)
def reindex_document_task(self, document_id: str) -> str:
    return asyncio.run(_reindex_document(document_id))


async def _reindex_document(document_id: str) -> str:
    from sqlalchemy import select, text

    from incident.infrastructure.db.models import Document, DocumentChunk, Embedding
    from incident.infrastructure.db.repositories.document_repository import DocumentRepository
    from incident.rag.ingestion.chunker import chunk_sections
    from incident.rag.ingestion.parsers import parse_file

    embedder = create_embedding_provider()

    async with async_session_factory() as session:
        result = await session.execute(
            select(Document).where(Document.id == uuid.UUID(document_id))
        )
        doc = result.scalar_one_or_none()
        if doc is None:
            return "not_found"

        repo = DocumentRepository(session)
        existing_chunks = await session.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == doc.id)
        )
        for chunk in existing_chunks.scalars():
            await session.delete(chunk)

        sections = parse_file(doc.source_path, "")
        chunks = chunk_sections(sections) if sections else []
        vectors = await embedder.embed([c["content"] for c in chunks]) if chunks else []

        for chunk_data, vector in zip(chunks, vectors):
            chunk = await repo.add_chunk(
                doc.id,
                chunk_data["chunk_index"],
                chunk_data["content"],
                chunk_data.get("section"),
            )
            await session.execute(
                text(
                    "UPDATE document_chunks SET search_vector = "
                    "to_tsvector('english', :content) WHERE id = :id"
                ),
                {"content": chunk_data["content"], "id": chunk.id},
            )
            session.add(
                Embedding(chunk_id=chunk.id, model=embedder.__class__.__name__, vector=vector)
            )

        await session.commit()
        return document_id
