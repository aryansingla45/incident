# Technical Requirements Document (TRD)

**Product:** Autonomous AI Incident Response Platform  
**Version:** 0.1.0  
**Date:** 2026-07-11

---

## 1. Technology Stack

| Layer | Technology | Version |
|-------|------------|---------|
| Language | Python | 3.13+ |
| API Framework | FastAPI | ≥0.115 |
| ASGI Server | Uvicorn | ≥0.32 |
| ORM | SQLAlchemy (async) | ≥2.0 |
| Migrations | Alembic | ≥1.14 |
| Database | PostgreSQL + pgvector | 17 |
| Cache / Queue | Redis | 7 |
| Task Queue | Celery | ≥5.4 |
| Orchestration | LangGraph | ≥0.2 |
| LLM | OpenAI (pluggable) | gpt-4o-mini default |
| Embeddings | OpenAI text-embedding-3-small | 1536 dims |
| Auth | JWT (HS256) + bcrypt | python-jose |
| HTTP Client | httpx | async |
| Observability | prometheus-client, OpenTelemetry | — |
| Containerization | Docker, Docker Compose | — |

---

## 2. Functional Requirements

### FR-001: Incident Management

- Create incidents with title, severity, alert payload, service tags
- List, retrieve, and track status (`open`, `investigating`, `resolved`, `closed`)
- Persist agent outputs, root causes, resolutions, and Markdown report

### FR-002: Investigation Orchestration

- Trigger investigation via API (async via Celery or sync via `CELERY_EAGER`)
- Execute LangGraph workflow with 12 agents
- Persist workflow and per-step state with idempotency keys
- Retry failed agent steps up to 3 times with exponential backoff

### FR-003: Evidence Collection Agents

| Agent | Requirement |
|-------|-------------|
| Metrics | Query Prometheus for error rate, latency, CPU, memory, throughput |
| Logs | Query logs; cluster errors; LLM summarization |
| Kubernetes | Pods, events, CrashLoopBackOff, OOMKilled, restarts |
| Deployment | Recent deployments, image changes, duration |
| Git | Commits/PRs in time window before incident |
| Documentation | Hybrid RAG search with service filter |
| Similar Incident | Search historical incidents by symptoms |

### FR-004: Analysis Agents

| Agent | Requirement |
|-------|-------------|
| Root Cause | Synthesize evidence; ranked causes with confidence |
| Resolution | Actionable steps with why, impact, risks |
| Report | Markdown: summary, timeline, causes, actions |
| Notification | Slack message + Jira ticket creation |

### FR-005: RAG System

- Parse Markdown, PDF, DOCX
- Semantic chunking (heading-aware for MD; overlap for others)
- Embed and store in pgvector (HNSW cosine index)
- Hybrid retrieval: vector similarity + ILIKE full-text + RRF merge
- Citations: `[doc:title#section]`
- Idempotent ingest by content hash

### FR-006: Provider Abstraction

- Pluggable interfaces: Metrics, Logs, Kubernetes, Deployment, Git, Notification, Ticketing, Documentation
- Registry pattern with stub defaults
- Environment-based configuration at startup

### FR-007: REST API

- JWT authentication with RBAC (`admin`, `sre`, `viewer`)
- CRUD incidents, trigger investigation, timeline, agent outputs, report
- Document upload and search
- Provider config (admin)
- SSE investigation progress stream
- Health, readiness, Prometheus metrics endpoints

### FR-008: Background Processing

- Celery tasks: `run_investigation`, `ingest_document`, `reindex_document`
- Idempotent workflow steps
- Task retry on failure

### FR-009: Observability

- Structured logging with request ID (`X-Request-ID`)
- Prometheus metrics endpoint
- OpenTelemetry instrumentation (FastAPI, httpx) when not in test mode

### FR-010: Security

- Password hashing (bcrypt)
- Role-based endpoint protection
- Prompt injection sanitization on alert text
- Secrets via environment variables only
- CORS configuration

---

## 3. Data Requirements

### Core Entities

- Users, API keys (schema)
- Incidents, incident events
- Workflows, workflow steps
- Documents, document chunks, embeddings
- Retrieval logs, retrieved chunks
- Deployments, metrics snapshots, log entries
- Conversations, messages (human feedback)
- Jira tickets, notifications, audit logs
- Provider configs, repositories

### Vector Storage

- Embedding dimension: **1536** (configurable via `EMBEDDING_DIMENSION`)
- Index: HNSW with `vector_cosine_ops`

---

## 4. Interface Requirements

### External APIs Consumed

| System | Protocol | Endpoints |
|--------|----------|-----------|
| Prometheus | HTTP | `/api/v1/query_range` |
| Kubernetes | API | CoreV1 pods, events |
| GitHub | REST | `/repos/{owner}/{repo}/commits` |
| Slack | REST | `chat.postMessage` |
| Jira | REST | `/rest/api/3/issue` |
| OpenAI | REST | Chat completions, embeddings |

### Exposed API

See [API-SPEC.md](./API-SPEC.md).

---

## 5. Performance Requirements

| Operation | Target |
|-----------|--------|
| Health check | < 50ms |
| Create incident | < 500ms |
| Trigger investigation (enqueue) | < 1s |
| Full investigation | 1–5 min (depends on providers/LLM) |
| Document search | < 2s for top-10 results |

---

## 6. Deployment Requirements

- Docker multi-stage build
- Compose services: postgres, redis, api, worker
- Entrypoint: `alembic upgrade head` + seed + uvicorn/celery
- Volume mount for documentation (`DOCS_PATH`)

See [DEPLOYMENT.md](./DEPLOYMENT.md).

---

## 7. Testing Requirements

| Type | Scope |
|------|-------|
| Unit | Agents, graph, RAG chunking, providers, security |
| Integration | Repositories, API (with Postgres) |
| E2E | Full investigation workflow with `CELERY_EAGER=true` |
| Mocks | Mock LLM, mock embeddings, respx for HTTP |

Run: `make test` or `python -m pytest tests/ -v`

---

## 8. Configuration Requirements

All configuration via environment variables (see `.env.example` and `src/incident/config.py`).

Required for production:

- `JWT_SECRET` (strong random value)
- `DATABASE_URL`
- `REDIS_URL` / `CELERY_*`
- `OPENAI_API_KEY` (optional; mocks used if unset)

Integration credentials as needed: `PROMETHEUS_URL`, `KUBECONFIG`, `GITHUB_TOKEN`, `SLACK_BOT_TOKEN`, `JIRA_*`.

---

## 9. Known Gaps (v1)

| Gap | Planned |
|-----|---------|
| Logs provider stub only | Loki / Cloud Logging integration |
| Deployment provider stub | CI/CD / K8s rollout history |
| Similar incident agent no data source | Vector search over past incidents |
| `provider_configs` DB not hot-reloaded | Runtime provider refresh |
| Celery worker uses mock LLM | Align with API deps |
| API keys table unused | API key auth |
| True PostgreSQL tsvector FTS | Replace ILIKE search |

---

## 10. References

- [ARD.md](./ARD.md)
- [DDD.md](./DDD.md)
- [DDDD.md](./DDDD.md)
- [API-SPEC.md](./API-SPEC.md)
