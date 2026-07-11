from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import text

from incident.domain.rag import DocumentSearchQuery, IngestDocumentRequest
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.rag.ingestion.pipeline import IngestionPipeline
from incident.rag.retrieval.hybrid import HybridRetriever


class DocumentService:
    def __init__(self, session: AsyncSession, embedder: EmbeddingProvider) -> None:
        self._session = session
        self._embedder = embedder

    async def ingest(self, request: IngestDocumentRequest):
        pipeline = IngestionPipeline(self._session, self._embedder)
        doc_id = await pipeline.ingest(
            title=request.title,
            source_path=request.source_path,
            content=request.content,
            doc_type=request.doc_type,
            service_name=request.service_name,
            tags=request.tags,
        )
        await self._session.commit()
        return doc_id

    async def search(self, query: DocumentSearchQuery, incident_id=None):
        retriever = HybridRetriever(self._session, self._embedder)
        return await retriever.search(query, incident_id=incident_id)
