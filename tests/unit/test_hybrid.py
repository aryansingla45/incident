import pytest

from incident.rag.retrieval.hybrid import reciprocal_rank_fusion
from incident.domain.rag import Citation, RetrievedChunkResult
import uuid


def _chunk(cid: str, score: float, rank: int) -> RetrievedChunkResult:
    uid = uuid.UUID(cid)
    return RetrievedChunkResult(
        chunk_id=uid,
        content=f"content-{cid}",
        score=score,
        rank=rank,
        citation=Citation(
            document_id=uid,
            chunk_id=uid,
            title="Doc",
            citation_text=f"[doc:Doc#{cid}]",
        ),
    )


def test_reciprocal_rank_fusion_merges_lists():
    id1 = "01326b69-9f11-4692-bb98-f769165e7412"
    id2 = "12345678-1234-5678-1234-567812345678"
    list_a = [_chunk(id1, 0.9, 1), _chunk(id2, 0.5, 2)]
    list_b = [_chunk(id2, 0.8, 1), _chunk(id1, 0.4, 2)]
    merged = reciprocal_rank_fusion([list_a, list_b])
    assert len(merged) == 2
    assert merged[0].chunk_id in {list_a[0].chunk_id, list_b[0].chunk_id}
