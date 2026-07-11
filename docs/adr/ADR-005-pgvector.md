# ADR-005: PostgreSQL pgvector for Embeddings

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Documentation and future similar-incident search require vector similarity. Options: dedicated vector DB (Pinecone, Weaviate), Elasticsearch dense vectors, PostgreSQL pgvector.

## Decision

Store embeddings in PostgreSQL using **pgvector**:

- Column: `vector(1536)` matching OpenAI `text-embedding-3-small`
- Index: HNSW with `vector_cosine_ops`
- Extension enabled in Alembic migration `001_initial_schema.py`
- Docker image: `pgvector/pgvector:pg17`

## Consequences

**Positive:**
- Single database for relational + vector data
- ACID transactions for ingest
- Simpler ops than separate vector store

**Negative:**
- Embedding dimension locked to config; migration needed to change model
- HNSW is approximate; recall tuning may be needed at scale

## References

- `alembic/versions/001_initial_schema.py`
- `EMBEDDING_DIMENSION` in `config.py`
