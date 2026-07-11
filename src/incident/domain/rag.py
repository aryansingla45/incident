import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    title: str
    section: str | None = None
    citation_text: str


class RetrievedChunkResult(BaseModel):
    chunk_id: uuid.UUID
    content: str
    score: float
    rank: int
    citation: Citation


class DocumentSearchQuery(BaseModel):
    query: str
    service_name: str | None = None
    tags: list[str] = Field(default_factory=list)
    limit: int = 10


class IngestDocumentRequest(BaseModel):
    title: str
    source_path: str
    content: str
    doc_type: str = "markdown"
    service_name: str | None = None
    tags: list[str] = Field(default_factory=list)
