import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from incident.domain.rag import DocumentSearchQuery, RetrievedChunkResult
from incident.infrastructure.embeddings.base import EmbeddingProvider


class VectorSearch:
    def __init__(self, session: AsyncSession, embedder: EmbeddingProvider) -> None:
        self._session = session
        self._embedder = embedder

    async def search(self, query: DocumentSearchQuery) -> list[RetrievedChunkResult]:
        from incident.domain.rag import Citation

        vector = await self._embedder.embed_query(query.query)
        vector_str = "[" + ",".join(str(v) for v in vector) + "]"

        tag_filter = ""
        params: dict = {"vector": vector_str, "limit": query.limit, "service_name": query.service_name}
        if query.service_name:
            tag_filter = "AND d.service_name = :service_name"

        sql = text(f"""
            SELECT dc.id, dc.content, dc.section, d.title, d.id as doc_id,
                   1 - (e.vector <=> :vector::vector) as score
            FROM document_chunks dc
            JOIN embeddings e ON e.chunk_id = dc.id
            JOIN documents d ON d.id = dc.document_id
            WHERE 1=1 {tag_filter}
            ORDER BY e.vector <=> :vector::vector
            LIMIT :limit
        """)
        result = await self._session.execute(sql, params)
        rows = result.fetchall()
        return [
            RetrievedChunkResult(
                chunk_id=row.id,
                content=row.content,
                score=float(row.score),
                rank=i + 1,
                citation=Citation(
                    document_id=row.doc_id,
                    chunk_id=row.id,
                    title=row.title,
                    section=row.section,
                    citation_text=f"[doc:{row.title}#{row.section or 'content'}]",
                ),
            )
            for i, row in enumerate(rows)
        ]


class FullTextSearch:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def search(self, query: DocumentSearchQuery) -> list[RetrievedChunkResult]:
        from incident.domain.rag import Citation

        tag_filter = ""
        params: dict = {"query": query.query, "limit": query.limit}
        if query.service_name:
            tag_filter = "AND d.service_name = :service_name"
            params["service_name"] = query.service_name

        sql = text(f"""
            SELECT dc.id, dc.content, dc.section, d.title, d.id as doc_id,
                   ts_rank_cd(dc.search_vector, plainto_tsquery('english', :query)) as score
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            WHERE dc.search_vector @@ plainto_tsquery('english', :query)
            {tag_filter}
            ORDER BY score DESC
            LIMIT :limit
        """)
        try:
            result = await self._session.execute(sql, params)
        except Exception:
            # Fallback if migration not applied
            from sqlalchemy import select
            from incident.infrastructure.db.models import Document, DocumentChunk

            stmt = (
                select(DocumentChunk, Document)
                .join(Document, Document.id == DocumentChunk.document_id)
                .where(DocumentChunk.content.ilike(f"%{query.query}%"))
            )
            if query.service_name:
                stmt = stmt.where(Document.service_name == query.service_name)
            stmt = stmt.limit(query.limit)
            result = await self._session.execute(stmt)
            rows = result.all()
            return [
                RetrievedChunkResult(
                    chunk_id=chunk.id,
                    content=chunk.content,
                    score=1.0,
                    rank=i + 1,
                    citation=Citation(
                        document_id=doc.id,
                        chunk_id=chunk.id,
                        title=doc.title,
                        section=chunk.section,
                        citation_text=f"[doc:{doc.title}#{chunk.section or 'content'}]",
                    ),
                )
                for i, (chunk, doc) in enumerate(rows)
            ]

        rows = result.fetchall()
        return [
            RetrievedChunkResult(
                chunk_id=row.id,
                content=row.content,
                score=float(row.score),
                rank=i + 1,
                citation=Citation(
                    document_id=row.doc_id,
                    chunk_id=row.id,
                    title=row.title,
                    section=row.section,
                    citation_text=f"[doc:{row.title}#{row.section or 'content'}]",
                ),
            )
            for i, row in enumerate(rows)
        ]


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievedChunkResult]], k: int = 60
) -> list[RetrievedChunkResult]:
    scores: dict[uuid.UUID, float] = {}
    chunks: dict[uuid.UUID, RetrievedChunkResult] = {}

    for results in result_lists:
        for rank, item in enumerate(results):
            scores[item.chunk_id] = scores.get(item.chunk_id, 0) + 1 / (k + rank + 1)
            chunks[item.chunk_id] = item

    sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
    return [
        RetrievedChunkResult(
            chunk_id=cid,
            content=chunks[cid].content,
            score=scores[cid],
            rank=i + 1,
            citation=chunks[cid].citation,
        )
        for i, cid in enumerate(sorted_ids)
    ]


class HybridRetriever:
    def __init__(self, session: AsyncSession, embedder: EmbeddingProvider) -> None:
        self._session = session
        self._embedder = embedder
        self._vector = VectorSearch(session, embedder)
        self._fulltext = FullTextSearch(session)

    async def search(
        self,
        query: DocumentSearchQuery,
        incident_id: uuid.UUID | None = None,
    ) -> list[RetrievedChunkResult]:
        from incident.infrastructure.db.models import RetrievedChunk, RetrievalLog

        vector_results = await self._vector.search(query)
        fulltext_results = await self._fulltext.search(query)
        merged = reciprocal_rank_fusion([vector_results, fulltext_results])
        results = merged[: query.limit]

        # Audit retrieval
        log = RetrievalLog(
            incident_id=incident_id,
            query=query.query,
            retrieval_type="hybrid",
            filters={"service_name": query.service_name, "tags": query.tags},
        )
        self._session.add(log)
        await self._session.flush()

        for i, r in enumerate(results):
            self._session.add(
                RetrievedChunk(
                    retrieval_log_id=log.id,
                    chunk_id=r.chunk_id,
                    score=r.score,
                    rank=i + 1,
                    citation=r.citation.citation_text,
                )
            )

        return results
