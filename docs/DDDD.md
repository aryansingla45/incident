# Detailed Design Document (DDDD)

**Product:** Autonomous AI Incident Response Platform  
**Version:** 0.1.0  
**Date:** 2026-07-11

---

## 1. Module Dependency Graph

```
main.py
  └── api/routers/*
        └── api/deps.py
              └── application/*
                    ├── domain/*
                    └── infrastructure/db/repositories/*
        └── graph/investigation_graph.py
              └── agents/*
                    ├── agents/base.py (AgentDeps)
                    └── infrastructure/providers/registry.py
                    └── infrastructure/llm/*
                    └── rag/retrieval/hybrid.py
        └── workers/tasks.py
              └── application/investigation_service.py
```

**Rule:** `agents` and `graph` never import from `api`.

---

## 2. LangGraph Detailed Design

### 2.1 State Schema

File: `src/incident/graph/state.py`

```python
class InvestigationState(TypedDict, total=False):
    incident_id: str
    workflow_id: str
    alert: dict[str, Any]
    context: dict[str, Any]
    agent_outputs: Annotated[dict[str, dict], operator.or_]  # merge reducer
    root_causes: list[dict]
    resolutions: list[dict]
    report: str
    errors: list[str]
    current_step: str
    collectors_to_run: list[str]
    awaiting_feedback: bool
```

### 2.2 Graph Topology

File: `src/incident/graph/investigation_graph.py`

| Node | Type | Input | Output |
|------|------|-------|--------|
| `incident_manager` | Agent | alert | agent_outputs.incident_manager |
| `planner` | Function | alert | collectors_to_run |
| `metrics_agent` … `similar_incident_agent` | Agent (parallel) | state + deps | agent_outputs.{name} |
| `rag_assembly` | Function | agent_outputs | context |
| `root_cause_agent` | Agent | all outputs | root_causes |
| `resolution_agent` | Agent | root_causes | resolutions |
| `report_generator` | Agent | all outputs | report markdown |
| `notification_agent` | Agent | report | Slack + Jira |
| `wait_for_feedback` | Function | — | awaiting_feedback=true |
| `store_investigation` | Function | — | awaiting_feedback=true |

### 2.3 Parallel Execution

Collectors fan out from `planner` and fan in to `rag_assembly`. LangGraph merges `agent_outputs` via `operator.or_`. Collector nodes do **not** set `current_step` to avoid `InvalidUpdateError` on concurrent writes.

### 2.4 Retry and Idempotency

```python
idempotency_key = f"{workflow_id}:{agent_name}"
# Skip if workflow_steps.status == completed
# Retry up to 3 times with sleep(2^attempt)
```

### 2.5 Investigation Service Sequence

```mermaid
sequenceDiagram
    participant API
    participant InvSvc as InvestigationService
    participant WFRepo as WorkflowRepository
    participant Graph as LangGraph
    participant IncRepo as IncidentRepository

    API->>InvSvc: run(incident_id)
    InvSvc->>WFRepo: create(workflow)
    InvSvc->>Graph: ainvoke(state)
    loop Each agent node
        Graph->>WFRepo: create_step / update_step
    end
    InvSvc->>WFRepo: update_status(COMPLETED)
    InvSvc->>IncRepo: update_agent_outputs
    InvSvc->>IncRepo: save_report
    InvSvc->>IncRepo: add_event (per agent)
```

---

## 3. Agent Detailed Design

### 3.1 Common Interface

```python
async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput
```

`AgentDeps` fields: `providers`, `llm`, `embedder`, `session`, `service`, `namespace`, `repo`.

### 3.2 Agent Catalog

| Agent | Time Window | Key Logic |
|-------|-------------|-----------|
| `incident_manager` | — | Sanitize title; init investigation |
| `metrics_agent` | 1h | `get_standard_metrics(service)` |
| `log_agent` | 1h | `query_logs`; LLM summary if clusters |
| `kubernetes_agent` | 1h | `investigate(namespace, service)` |
| `deployment_agent` | 4h | `get_recent_deployments` |
| `git_agent` | 4h | `get_recent_changes(repo)` |
| `documentation_agent` | — | `HybridRetriever.search(limit=5)` |
| `similar_incident_agent` | — | `context.similar_incidents` |
| `root_cause_agent` | — | LLM JSON: ranked causes |
| `resolution_agent` | — | LLM JSON: remediation steps |
| `report_generator` | — | Assemble Markdown from state |
| `notification_agent` | — | Slack + Jira via providers |

### 3.3 Prompt Injection Guard

```python
def sanitize_prompt_input(text: str) -> str:
    # Filters: "ignore previous", "system:", etc.
    # Truncates to 10,000 chars
```

---

## 4. RAG Detailed Design

### 4.1 Ingestion Pipeline

File: `src/incident/rag/ingestion/pipeline.py`

```
content → SHA-256 hash → dedup check
       → parse_file (md/pdf/docx)
       → chunk_sections (800 chars, 100 overlap)
       → embedder.embed(texts)
       → INSERT documents, document_chunks, embeddings
```

### 4.2 Hybrid Retrieval

File: `src/incident/rag/retrieval/hybrid.py`

```
query → embed_query(vector)
     → VectorSearch: pgvector <=> cosine, filter service_name
     → FullTextSearch: ILIKE %query%
     → reciprocal_rank_fusion(lists, k=60)
     → top N RetrievedChunkResult with Citation
```

### 4.3 Citation Format

```
[doc:{title}#{section}]
```

---

## 5. Provider Detailed Design

### 5.1 Interface Hierarchy

File: `src/incident/infrastructure/providers/base.py`

```
MetricsProvider.query_range()
MetricsProvider.get_standard_metrics()

LogsProvider.query_logs()
KubernetesProvider.investigate()
DeploymentProvider.get_recent_deployments()
GitProvider.get_recent_changes()
NotificationProvider.send()
TicketingProvider.create_ticket()
DocumentationProvider.list_documents() / read_document()
```

### 5.2 Registry

File: `src/incident/infrastructure/providers/registry.py`

- Singleton via `get_provider_registry()`
- Defaults: stub implementations
- `configure_providers()` at startup replaces with real implementations

### 5.3 Prometheus Queries

| Metric | PromQL Pattern |
|--------|----------------|
| error_rate | `rate(http_requests_total{status=~"5.."}[5m]) / rate(...)` |
| latency_p99 | `histogram_quantile(0.99, ...)` |
| cpu | `rate(container_cpu_usage_seconds_total{pod=~"..."}[5m])` |
| memory | `container_memory_usage_bytes{pod=~"..."}` |
| throughput | `rate(http_requests_total[5m])` |

---

## 6. Database Detailed Design

### 6.1 Key Indexes

| Table | Index |
|-------|-------|
| `incidents` | `status` |
| `incident_events` | `incident_id` |
| `workflow_steps` | `workflow_id`, unique `idempotency_key` |
| `documents` | `content_hash` (unique), `service_name` |
| `embeddings` | HNSW on `vector` (cosine) |

### 6.2 JSONB Columns

| Table | Column | Content |
|-------|--------|---------|
| `incidents` | `alert_payload`, `agent_outputs`, `root_causes`, `resolutions` | Investigation artifacts |
| `workflows` | `graph_state` | Final LangGraph state |
| `workflow_steps` | `output` | Per-agent AgentOutput JSON |

---

## 7. API Layer Design

### 7.1 Dependency Injection

File: `src/incident/api/deps.py`

| Dependency | Provides |
|------------|----------|
| `get_db()` | AsyncSession (commit on success) |
| `get_providers()` | ProviderRegistry singleton |
| `get_llm()` | OpenAI or MockLLMProvider |
| `get_embedder()` | OpenAI or MockEmbeddingProvider |
| `require_role(*roles)` | RBAC guard |

### 7.2 Investigation Trigger Modes

```python
if os.getenv("CELERY_EAGER") == "true":
    # Synchronous: InvestigationService.run() in request
else:
    # Async: run_investigation_task.delay(incident_id)
```

---

## 8. Celery Task Design

File: `src/incident/workers/tasks.py`

| Task | Args | Idempotency |
|------|------|-------------|
| `run_investigation_task` | `incident_id: str` | Via workflow_steps |
| `ingest_document_task` | title, path, content, service | Via content_hash |
| `reindex_document_task` | `document_id: str` | Delete + re-chunk |

**Note:** Worker currently uses `MockLLMProvider` and `MockEmbeddingProvider` — align with API deps in future release.

---

## 9. Observability Design

| Component | Implementation |
|-----------|----------------|
| Logging | JSON-ish format with `request_id` |
| Metrics | `http_requests_total`, `http_request_duration_seconds`, `investigation_duration_seconds`, `rag_search_total` |
| Tracing | OpenTelemetry FastAPI + httpx (disabled when `ENVIRONMENT=test`) |

---

## 10. Error Handling Strategy

| Layer | Strategy |
|-------|----------|
| Agent | Catch exception → `AgentOutput(success=false, error=...)` |
| Provider | Return empty/stub result; K8s adds `issues[]` |
| API | HTTPException 401/403/404 |
| Celery | `max_retries=3`, `default_retry_delay=60` |
| DB session | Rollback on exception in `get_db()` |

---

## 11. File Reference Index

| Concern | Primary Files |
|---------|---------------|
| App entry | `src/incident/main.py` |
| Config | `src/incident/config.py` |
| Graph | `src/incident/graph/investigation_graph.py` |
| Agents | `src/incident/agents/*.py` |
| RAG | `src/incident/rag/` |
| DB models | `src/incident/infrastructure/db/models/__init__.py` |
| Migrations | `alembic/versions/001_initial_schema.py` |
| Tests | `tests/unit/`, `tests/integration/`, `tests/e2e/` |

---

## 12. References

- [DDD.md](./DDD.md)
- [API-SPEC.md](./API-SPEC.md)
- [adr/](./adr/)
