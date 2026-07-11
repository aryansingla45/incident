# Architecture Requirements Document (ARD)

**Product:** Autonomous AI Incident Response Platform  
**Version:** 0.1.0  
**Date:** 2026-07-11  
**Status:** Implemented (v1)

---

## 1. Executive Summary

The platform automates the first ~80% of production incident investigation for SRE, DevOps, and backend engineering teams. It is **not** a chatbot or monitoring dashboard. It performs real investigations across metrics, logs, Kubernetes, deployments, Git, documentation, and historical incidents; reasons over evidence via specialized AI agents; and produces root-cause analysis, remediation guidance, incident reports, and outbound notifications.

---

## 2. Business Objectives

| Objective | Success Criteria |
|-----------|------------------|
| Reduce mean time to investigate (MTTI) | Automated evidence collection within minutes of alert |
| Standardize incident response | Repeatable LangGraph workflow with auditable steps |
| Preserve institutional knowledge | RAG over runbooks; similar-incident search |
| Integrate with existing toolchain | Prometheus, K8s, GitHub, Slack, Jira |
| Support human-in-the-loop | Investigation pauses for feedback before closure |

---

## 3. Stakeholders

| Role | Interest |
|------|----------|
| SRE / On-call engineer | Fast context, actionable recommendations |
| Platform / DevOps | Extensible providers, observable operations |
| Security / Compliance | Auth, audit logs, credential isolation |
| Engineering leadership | Executive summaries, Jira tracking |

---

## 4. Scope

### In Scope (v1)

- Incident creation from alerts or API
- Multi-agent LangGraph orchestration (12 agents)
- Provider abstractions with concrete integrations
- Hybrid RAG (vector + keyword) over documentation
- REST API, JWT RBAC, SSE progress streaming
- Async background processing (Celery + Redis)
- PostgreSQL 17 + pgvector persistence
- Docker Compose deployment

### Out of Scope (v1)

- Automated remediation (rollback, scale) — future
- Multi-tenant organizations — future
- Real-time log streaming from Loki/Elasticsearch — stub only
- API key authentication — schema only
- Web UI — API-only

---

## 5. Architecture Principles

1. **Clean Architecture** — Business logic in application/domain; infrastructure is swappable.
2. **Single responsibility agents** — One agent, one concern; composable via LangGraph.
3. **Graceful degradation** — Provider failures do not halt the workflow.
4. **Idempotent workflows** — Steps are retryable without duplicate side effects.
5. **Evidence-first** — All AI outputs include citations and structured evidence.
6. **Async by default** — Long investigations run in Celery workers.

---

## 6. High-Level Architecture

```mermaid
flowchart TB
    subgraph clients [Clients]
        Alert[Alert Webhook / API]
        SRE[SRE Tools / UI]
    end

    subgraph platform [Incident Response Platform]
        API[FastAPI REST + SSE]
        APP[Application Services]
        GRAPH[LangGraph Orchestration]
        AGENTS[12 Specialized Agents]
        RAG[RAG Pipeline]
        WORKERS[Celery Workers]
    end

    subgraph data [Data]
        PG[(PostgreSQL + pgvector)]
        REDIS[(Redis)]
    end

    subgraph external [External Systems]
        PROM[Prometheus]
        K8S[Kubernetes]
        GH[GitHub]
        SLACK[Slack]
        JIRA[Jira]
        DOCS[Filesystem / Docs]
    end

    Alert --> API
    SRE --> API
    API --> APP
    APP --> GRAPH
    GRAPH --> AGENTS
    AGENTS --> RAG
    API --> WORKERS
    WORKERS --> GRAPH
    APP --> PG
    RAG --> PG
    WORKERS --> REDIS
    AGENTS --> PROM
    AGENTS --> K8S
    AGENTS --> GH
    AGENTS --> SLACK
    AGENTS --> JIRA
    AGENTS --> DOCS
```

---

## 7. Component Overview

| Component | Responsibility |
|-----------|----------------|
| **API Layer** | REST endpoints, auth, rate limiting, SSE |
| **Application Layer** | Incident, investigation, document use cases |
| **Domain Layer** | Pure models: incidents, workflows, RAG, agent outputs |
| **Graph Layer** | LangGraph state machine, planner, parallel collectors |
| **Agents** | Evidence gathering and synthesis |
| **RAG** | Ingestion, chunking, embedding, hybrid retrieval |
| **Infrastructure** | DB, providers, LLM, embeddings, observability |
| **Workers** | Background investigation and document indexing |

---

## 8. Investigation Workflow (Logical)

```
Alert Received
    → Incident Created
    → Incident Manager
    → Planner (select collectors)
    → Parallel: Metrics | Logs | K8s | Deployment | Git | Docs | Similar
    → RAG Assembly
    → Root Cause Analysis
    → Resolution Suggestions
    → Report Generation
    → Notifications (Slack + Jira)
    → Wait for Human Feedback
    → Store Investigation
```

---

## 9. Non-Functional Requirements

| NFR | Target |
|-----|--------|
| Availability | Stateless API; worker horizontal scaling |
| Latency | API < 200ms for CRUD; investigation async |
| Scalability | Celery workers; connection pooling |
| Security | JWT, RBAC, env-based secrets, input sanitization |
| Observability | Structured logs, request IDs, Prometheus metrics, OpenTelemetry |
| Testability | Mock LLM/providers; unit + integration + e2e tests |
| Maintainability | Phased delivery; modular providers and agents |

---

## 10. Constraints

- Python 3.13, FastAPI, SQLAlchemy 2.x async
- PostgreSQL 17 with pgvector extension
- OpenAI as default LLM (pluggable)
- Docker Compose for local/production bootstrap

---

## 11. Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| LLM non-determinism | Structured JSON output; mock LLM in CI |
| Provider outage | Stubs + partial evidence; RCA proceeds |
| Long investigations | Celery timeouts; per-step persistence |
| Prompt injection | `sanitize_prompt_input()` on user alert text |
| Secret leakage | Env vars only; no credentials in logs |

---

## 12. References

- [TRD.md](./TRD.md) — Technical requirements
- [DDD.md](./DDD.md) — Domain model
- [DDDD.md](./DDDD.md) — Detailed design
- [API-SPEC.md](./API-SPEC.md) — REST API
- [DEPLOYMENT.md](./DEPLOYMENT.md) — Operations guide
- [adr/](./adr/) — Architecture decision records
