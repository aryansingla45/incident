from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.deps import get_db, get_embedder, require_role
from incident.application.document_service import DocumentService
from incident.domain.rag import DocumentSearchQuery, IngestDocumentRequest
from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.embeddings.base import EmbeddingProvider

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    service_name: str | None = Form(None),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    embedder: EmbeddingProvider = Depends(get_embedder),
    user: User = Depends(require_role(UserRole.SRE, UserRole.ADMIN)),
):
    content = (await file.read()).decode("utf-8", errors="replace")
    service = DocumentService(session, embedder)
    doc_id = await service.ingest(
        IngestDocumentRequest(
            title=title,
            source_path=file.filename or "upload.md",
            content=content,
            doc_type=file.filename.split(".")[-1] if file.filename else "markdown",
            service_name=service_name,
        )
    )
    return {"document_id": str(doc_id)}


@router.get("/search")
async def search_documents(
    q: str,
    service_name: str | None = None,
    limit: int = 10,
    session: AsyncSession = Depends(get_db),
    embedder: EmbeddingProvider = Depends(get_embedder),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = DocumentService(session, embedder)
    results = await service.search(DocumentSearchQuery(query=q, service_name=service_name, limit=limit))
    return [
        {
            "chunk_id": str(r.chunk_id),
            "content": r.content,
            "score": r.score,
            "citation": r.citation.citation_text,
        }
        for r in results
    ]
