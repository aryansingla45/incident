# Architecture Decision Records (ADR)

Index of architecture decisions for the Incident Response Platform.

| ID | Title | Status |
|----|-------|--------|
| [ADR-001](./adr/ADR-001-langgraph-orchestration.md) | LangGraph for multi-agent orchestration | Accepted |
| [ADR-002](./adr/ADR-002-provider-abstraction.md) | Provider abstraction with stub defaults | Accepted |
| [ADR-003](./adr/ADR-003-workflow-idempotency.md) | Workflow step idempotency keys | Accepted |
| [ADR-004](./adr/ADR-004-hybrid-rag.md) | Hybrid RAG retrieval (vector + keyword + RRF) | Accepted |
| [ADR-005](./adr/ADR-005-pgvector.md) | PostgreSQL pgvector for embeddings | Accepted |
| [ADR-006](./adr/ADR-006-clean-architecture.md) | Clean architecture layering | Accepted |
| [ADR-007](./adr/ADR-007-celery-async.md) | Celery for async investigations | Accepted |
| [ADR-008](./adr/ADR-008-mock-llm-fallback.md) | Mock LLM/embedder for zero-config dev | Accepted |
| [ADR-009](./adr/ADR-009-agent-output-schema.md) | Standardized AgentOutput JSON schema | Accepted |
| [ADR-010](./adr/ADR-010-sse-polling.md) | SSE via incident_events polling | Accepted |

## Format

Each ADR follows:

- **Status:** Proposed | Accepted | Deprecated | Superseded
- **Context:** Forces at play
- **Decision:** What we chose
- **Consequences:** Positive and negative outcomes

## Creating New ADRs

1. Copy template from any existing ADR
2. Number sequentially: `ADR-NNN-short-title.md`
3. Update this index
