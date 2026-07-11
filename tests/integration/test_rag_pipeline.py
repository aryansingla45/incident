import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from incident.domain.rag import DocumentSearchQuery, IngestDocumentRequest
from incident.application.document_service import DocumentService
from incident.infrastructure.db.models import Base
from incident.infrastructure.embeddings.mock_embeddings import MockEmbeddingProvider


RUNBOOK = """# API Runbook

## High Error Rate

When error rate exceeds 12%, rollback the deployment.

## Rollback

Use kubectl rollout undo.
"""


@pytest_asyncio.fixture
async def rag_session(database_url, postgres_available):
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_ingest_and_search(rag_session):
    service = DocumentService(rag_session, MockEmbeddingProvider())
    doc_id = await service.ingest(
        IngestDocumentRequest(
            title="API Runbook",
            source_path="api-runbook.md",
            content=RUNBOOK,
            doc_type="markdown",
            service_name="api",
        )
    )
    assert doc_id is not None

    results = await service.search(
        DocumentSearchQuery(query="error rate rollback", service_name="api", limit=5)
    )
    assert len(results) >= 1
    assert "doc:" in results[0].citation.citation_text
