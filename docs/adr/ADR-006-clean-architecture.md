# ADR-006: Clean Architecture Layering

**Status:** Accepted  
**Date:** 2026-07-11

## Context

The platform must remain testable and extensible as agents, providers, and APIs grow.

## Decision

Enforce dependency direction:

```
api → application → domain
infrastructure implements repositories and providers
agents/graph consume application + infrastructure via deps
agents NEVER import from api
```

Layers:
- **domain/** — Pydantic models, enums, no I/O
- **application/** — Use case services
- **infrastructure/** — DB, providers, LLM, observability
- **api/** — FastAPI routers, auth, middleware
- **agents/** + **graph/** — Orchestration
- **rag/** — Ingestion and retrieval

## Consequences

**Positive:**
- Clear boundaries; easy to test services in isolation
- Swappable infrastructure

**Negative:**
- More files and indirection for small features
- Some duplication between domain enums and DB enums

## References

- Project layout in `README.md` and `docs/ARD.md`
