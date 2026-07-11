# Documentation Index

Autonomous AI Incident Response Platform — technical documentation.

## Core Documents

| Document | Description |
|----------|-------------|
| [ARD.md](./ARD.md) | **Architecture Requirements Document** — business objectives, high-level architecture, NFRs |
| [TRD.md](./TRD.md) | **Technical Requirements Document** — stack, functional requirements, interfaces |
| [DDD.md](./DDD.md) | **Domain-Driven Design** — bounded contexts, aggregates, ubiquitous language |
| [DDDD.md](./DDDD.md) | **Detailed Design Document** — modules, sequences, agent/RAG/DB design |
| [API-SPEC.md](./API-SPEC.md) | **REST API Specification** — endpoints, auth, request/response schemas |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | **Deployment Guide** — Docker, env vars, production, troubleshooting |

## Architecture Decision Records

| Document | Decision |
|----------|----------|
| [adr/README.md](./adr/README.md) | ADR index |
| [ADR-001](./adr/ADR-001-langgraph-orchestration.md) | LangGraph orchestration |
| [ADR-002](./adr/ADR-002-provider-abstraction.md) | Provider abstraction |
| [ADR-003](./adr/ADR-003-workflow-idempotency.md) | Workflow idempotency |
| [ADR-004](./adr/ADR-004-hybrid-rag.md) | Hybrid RAG |
| [ADR-005](./adr/ADR-005-pgvector.md) | pgvector storage |
| [ADR-006](./adr/ADR-006-clean-architecture.md) | Clean architecture |
| [ADR-007](./adr/ADR-007-celery-async.md) | Celery async jobs |
| [ADR-008](./adr/ADR-008-mock-llm-fallback.md) | Mock LLM fallback |
| [ADR-009](./adr/ADR-009-agent-output-schema.md) | AgentOutput schema |
| [ADR-010](./adr/ADR-010-sse-polling.md) | SSE polling |

## Quick Links

- [Project README](../README.md)
- [Environment template](../.env.example)
- [Docker Compose](../docker-compose.yml)

## Document Map

```mermaid
flowchart TD
    ARD[ARD] --> TRD[TRD]
    ARD --> DDD[DDD]
    DDD --> DDDD[DDDD]
    TRD --> API[API-SPEC]
    TRD --> DEP[DEPLOYMENT]
    DDDD --> ADR[ADR folder]
```
