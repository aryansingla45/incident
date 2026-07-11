# Domain-Driven Design (DDD) Document

**Product:** Autonomous AI Incident Response Platform  
**Version:** 0.1.0  
**Date:** 2026-07-11

---

## 1. Bounded Contexts

```mermaid
flowchart LR
    subgraph incident_ctx [Incident Management]
        INC[Incident]
        EVT[IncidentEvent]
        WF[Workflow]
    end

    subgraph investigation_ctx [Investigation]
        AGT[AgentOutput]
        RCA[RootCause]
        RES[Resolution]
        RPT[InvestigationReport]
    end

    subgraph knowledge_ctx [Knowledge / RAG]
        DOC[Document]
        CHK[DocumentChunk]
        CIT[Citation]
    end

    subgraph integration_ctx [Integrations]
        PRV[ProviderConfig]
        NOT[Notification]
        TKT[JiraTicket]
    end

    subgraph identity_ctx [Identity]
        USR[User]
        KEY[ApiKey]
    end

    incident_ctx --> investigation_ctx
    investigation_ctx --> knowledge_ctx
    investigation_ctx --> integration_ctx
    identity_ctx --> incident_ctx
```

---

## 2. Ubiquitous Language

| Term | Definition |
|------|------------|
| **Incident** | A production issue requiring investigation; created from an alert or manually |
| **Alert** | Structured payload describing the triggering condition (e.g. error rate threshold) |
| **Investigation** | A single LangGraph execution against an incident |
| **Workflow** | Persisted graph run with status and state |
| **Workflow Step** | One agent execution within a workflow; idempotent and retryable |
| **Agent** | Specialized module with single responsibility (metrics, logs, RCA, etc.) |
| **Evidence** | Structured data collected by an agent supporting analysis |
| **Root Cause** | Hypothesis with confidence, reasoning, and affected services |
| **Resolution** | Recommended action with impact and risk assessment |
| **Citation** | Reference to a document chunk used in RAG-backed answers |
| **Provider** | External system adapter (Prometheus, K8s, GitHub, etc.) |
| **Runbook** | Operational documentation ingested into the knowledge base |

---

## 3. Aggregates

### 3.1 Incident (Aggregate Root)

**Root:** `Incident`  
**Entities:** `IncidentEvent`  
**Value Objects:** `IncidentSeverity`, `IncidentStatus`, `AlertPayload`, `ServiceTags`

**Invariants:**
- Title is required
- Status transitions: `open` → `investigating` → `resolved` / `closed`
- `agent_outputs` updated only by investigation completion
- Events are append-only

**Domain model:** `src/incident/domain/incident.py`

```python
class IncidentSeverity: LOW | MEDIUM | HIGH | CRITICAL
class IncidentStatus: OPEN | INVESTIGATING | RESOLVED | CLOSED

class CreateIncident:
    title: str
    severity: IncidentSeverity
    alert_payload: dict
    service_tags: list[str]

class IncidentSummary:
    id, title, severity, status, service_tags, created_at, updated_at
```

---

### 3.2 Workflow (Aggregate Root)

**Root:** `Workflow`  
**Entities:** `WorkflowStep`

**Invariants:**
- One active workflow per incident investigation run
- Step `idempotency_key` is globally unique: `{workflow_id}:{agent_name}`
- Completed steps are not re-executed on retry

**Domain model:** `src/incident/domain/workflow.py`

```python
class WorkflowStatus: PENDING | RUNNING | COMPLETED | FAILED | CANCELLED
class StepStatus: PENDING | RUNNING | COMPLETED | FAILED | SKIPPED

class AgentOutput:
    agent_name, success, summary, evidence, citations, confidence, error

class RootCause:
    description, confidence, evidence, reasoning, affected_services

class Resolution:
    action, why, expected_impact, risks, priority

class InvestigationReport:
    executive_summary, timeline, root_causes, recommended_actions,
    next_steps, lessons_learned, markdown
```

---

### 3.3 Document (Aggregate Root)

**Root:** `Document`  
**Entities:** `DocumentChunk`, `Embedding`

**Invariants:**
- `content_hash` (SHA-256) is unique — duplicate content is not re-ingested
- Chunks belong to exactly one document
- One embedding per chunk

**Domain model:** `src/incident/domain/rag.py`

```python
class IngestDocumentRequest:
    title, source_path, content, doc_type, service_name, tags

class DocumentSearchQuery:
    query, service_name, tags, limit

class Citation:
    document_id, chunk_id, title, section, citation_text

class RetrievedChunkResult:
    chunk_id, content, score, rank, citation
```

---

### 3.4 User (Aggregate Root)

**Root:** `User`  
**Entities:** `ApiKey` (schema only in v1)

**Roles:** `admin`, `sre`, `viewer`

**Invariants:**
- Email is unique
- Admin role bypasses all RBAC checks
- Inactive users cannot authenticate

---

## 4. Domain Services

| Service | Responsibility | Location |
|---------|----------------|----------|
| `IncidentService` | Create/list/get incidents; timeline; report | `application/incident_service.py` |
| `InvestigationService` | Run LangGraph; persist outputs | `application/investigation_service.py` |
| `DocumentService` | Ingest and search documents | `application/document_service.py` |
| `ProviderConfigService` | Manage provider registry entries | `application/provider_config_service.py` |

Domain services orchestrate repositories and graph execution; they contain no HTTP or provider protocol details.

---

## 5. Repositories

| Repository | Aggregate | Location |
|------------|-----------|----------|
| `IncidentRepository` | Incident | `infrastructure/db/repositories/incident_repository.py` |
| `WorkflowRepository` | Workflow, WorkflowStep | `infrastructure/db/repositories/workflow_repository.py` |
| `DocumentRepository` | Document, DocumentChunk | `infrastructure/db/repositories/document_repository.py` |
| `ProviderConfigRepository` | ProviderConfig | `infrastructure/db/repositories/provider_config_repository.py` |

---

## 6. Context Map

| Upstream | Downstream | Relationship |
|----------|------------|--------------|
| Identity | Incident Management | ACL (JWT user context) |
| Incident Management | Investigation | Customer-Supplier |
| Investigation | Knowledge (RAG) | Conformist (uses retrieval) |
| Investigation | Integrations | Anti-Corruption Layer (providers) |

---

## 7. Domain Events

| Event | Trigger | Payload |
|-------|---------|---------|
| `incident_created` | POST /incidents | title, source |
| `agent_completed` | Each agent node | full AgentOutput |
| Investigation completed | Graph END | report, root_causes, resolutions |

Events are stored in `incident_events` and drive SSE streaming.

---

## 8. Anti-Corruption Layers

### Provider Layer

External systems expose vendor-specific APIs. The provider layer translates to domain types:

- `MetricResult`, `LogResult`, `KubernetesResult`, `GitResult`, etc.
- Defined in `infrastructure/providers/base.py`

### LLM Layer

`LLMProvider` abstracts OpenAI vs mock; agents never call OpenAI directly.

### Embedding Layer

`EmbeddingProvider` abstracts vector generation for RAG.

---

## 9. Entity-Relationship (Conceptual)

```
User ──< Incident ──< IncidentEvent
              │
              ├──< Workflow ──< WorkflowStep
              ├──< MetricsSnapshot
              ├──< LogEntry
              ├──< Notification
              ├──< JiraTicket
              └──< Conversation ──< Message

Document ──< DocumentChunk ──< Embedding
```

---

## 10. References

- [DDDD.md](./DDDD.md) — Implementation-level design
- [ARD.md](./ARD.md) — Architecture overview
- `src/incident/domain/` — Source of truth for domain models
