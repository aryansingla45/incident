# ADR-004: Hybrid RAG Retrieval

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Runbook retrieval must handle both semantic similarity ("how to rollback API") and exact keyword matches ("CrashLoopBackOff"). Vector-only search misses exact terms; keyword-only misses paraphrases.

## Decision

Implement **HybridRetriever** combining:

1. **Vector search** — pgvector cosine distance on query embedding
2. **Full-text search** — SQL `ILIKE` on chunk content (v1; tsvector planned)
3. **Reciprocal Rank Fusion** (k=60) to merge ranked lists

Metadata filter: optional `service_name` on documents.

## Consequences

**Positive:**
- Better recall than either method alone
- No external reranker API dependency
- Citations attached to every result

**Negative:**
- ILIKE is not true BM25/FTS; may be slow at scale
- `search_vector` column exists but unused
- `retrieval_logs` table not populated by search API yet

## References

- `src/incident/rag/retrieval/hybrid.py`
