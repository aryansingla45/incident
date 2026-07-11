# API Specification

**Product:** Autonomous AI Incident Response Platform  
**Version:** v1 (`/api/v1`)  
**Base URL:** `http://localhost:8000`  
**Date:** 2026-07-11

---

## 1. Overview

REST API for incident management, investigation orchestration, documentation RAG, and provider configuration. Authenticated endpoints use **JWT Bearer** tokens.

### Content Types

- Request: `application/json` (except file upload: `multipart/form-data`)
- Response: `application/json`
- SSE stream: `text/event-stream`

### Authentication Header

```
Authorization: Bearer <access_token>
```

---

## 2. Roles and Authorization

| Role | Permissions |
|------|-------------|
| `admin` | All endpoints |
| `sre` | Create incidents, investigate, upload docs, read all |
| `viewer` | Read-only |

`admin` bypasses role checks on all protected endpoints.

---

## 3. Operations Endpoints

### GET /health

Liveness probe. No authentication.

**Response 200:**
```json
{"status": "healthy"}
```

---

### GET /ready

Readiness probe. No authentication.

**Response 200:**
```json
{"status": "ready"}
```

---

### GET /metrics

Prometheus metrics. No authentication.

**Response 200:** `text/plain` (Prometheus exposition format)

---

## 4. Authentication

### POST /api/v1/auth/token

Obtain JWT access token. No authentication required.

**Request:**
```json
{
  "email": "admin@incident.local",
  "password": "admin123"
}
```

**Response 200:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**Response 401:**
```json
{"detail": "Invalid credentials"}
```

**Token payload (decoded):**
```json
{
  "sub": "<user-uuid>",
  "role": "admin",
  "exp": 1234567890
}
```

---

## 5. Incidents

### POST /api/v1/incidents

Create a new incident.

**Auth:** `sre`, `admin`  
**Rate limit:** 30/minute

**Request:**
```json
{
  "title": "API Error Rate > 12%",
  "description": "Optional description",
  "severity": "critical",
  "alert_payload": {
    "metric": "error_rate",
    "value": 0.15,
    "service": "api",
    "namespace": "production"
  },
  "service_tags": ["api", "production"]
}
```

| Field | Type | Required | Values |
|-------|------|----------|--------|
| `title` | string | Yes | — |
| `description` | string | No | — |
| `severity` | string | No | `low`, `medium`, `high`, `critical` (default: `medium`) |
| `alert_payload` | object | No | Arbitrary alert metadata |
| `service_tags` | string[] | No | Service identifiers |

**Response 201:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "API Error Rate > 12%",
  "severity": "critical",
  "status": "open",
  "service_tags": ["api", "production"],
  "created_at": "2026-07-11T10:00:00Z",
  "updated_at": "2026-07-11T10:00:00Z"
}
```

---

### GET /api/v1/incidents

List incidents.

**Auth:** `viewer`, `sre`, `admin`

**Query parameters:**

| Param | Type | Default |
|-------|------|---------|
| `limit` | int | 50 |
| `offset` | int | 0 |

**Response 200:** Array of `IncidentSummary` (same shape as create response).

---

### GET /api/v1/incidents/{incident_id}

Get incident details.

**Auth:** `viewer`, `sre`, `admin`

**Response 200:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "API Error Rate > 12%",
  "status": "investigating",
  "severity": "critical",
  "service_tags": ["api"],
  "agent_outputs": {
    "metrics_agent": {
      "agent_name": "metrics_agent",
      "success": true,
      "summary": "Retrieved 5 metric series for api",
      "evidence": [],
      "citations": [],
      "confidence": 0.9
    }
  },
  "created_at": "2026-07-11T10:00:00Z"
}
```

**Response 404:** `{"detail": "Incident not found"}`

---

### GET /api/v1/incidents/{incident_id}/timeline

Get incident event timeline.

**Auth:** `viewer`, `sre`, `admin`

**Response 200:**
```json
[
  {
    "id": "...",
    "event_type": "agent_completed",
    "agent_name": "metrics_agent",
    "payload": { "summary": "...", "success": true },
    "created_at": "2026-07-11T10:01:00Z"
  }
]
```

---

### GET /api/v1/incidents/{incident_id}/agents

Get all agent outputs for an incident.

**Auth:** `viewer`, `sre`, `admin`

**Response 200:** JSON object keyed by agent name (contents of `agent_outputs`).

---

### GET /api/v1/incidents/{incident_id}/report

Get generated Markdown incident report.

**Auth:** `viewer`, `sre`, `admin`

**Response 200:**
```json
{
  "markdown": "# Incident Report: API Error Rate > 12%\n\n## Executive Summary\n..."
}
```

**Response 404:** Report not yet generated.

---

### POST /api/v1/incidents/{incident_id}/investigate

Trigger investigation workflow.

**Auth:** `sre`, `admin`

**Request:** No body.

**Response 200 (async — default):**
```json
{
  "status": "queued",
  "incident_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": "celery-task-uuid"
}
```

**Response 200 (sync — `CELERY_EAGER=true`):**
```json
{
  "status": "completed",
  "incident_id": "...",
  "result": { "agent_outputs": { ... }, "awaiting_feedback": true }
}
```

**Response 404:** Incident not found.

---

### GET /api/v1/incidents/{incident_id}/stream

Server-Sent Events stream of investigation progress.

**Auth:** `viewer`, `sre`, `admin`

**Response:** `text/event-stream`

**Events:**
```
event: agent_completed
data: {"agent": "metrics_agent", "payload": {...}, "created_at": "..."}

event: complete
data: {"status": "done"}
```

Polls `incident_events` every 2 seconds for up to ~4 minutes.

---

## 6. Documents (RAG)

### POST /api/v1/documents/upload

Upload and index documentation.

**Auth:** `sre`, `admin`  
**Content-Type:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `title` | string | Yes |
| `file` | file | Yes |
| `service_name` | string | No |

**Response 200:**
```json
{
  "document_id": "660e8400-e29b-41d4-a716-446655440001"
}
```

Duplicate content (same SHA-256 hash) returns existing document ID.

---

### GET /api/v1/documents/search

Search indexed documentation.

**Auth:** `viewer`, `sre`, `admin`

**Query parameters:**

| Param | Type | Required | Default |
|-------|------|----------|---------|
| `q` | string | Yes | — |
| `service_name` | string | No | — |
| `limit` | int | No | 10 |

**Response 200:**
```json
[
  {
    "chunk_id": "...",
    "content": "When error rate exceeds 12%, rollback...",
    "score": 0.032,
    "citation": "[doc:API Runbook#High Error Rate]"
  }
]
```

---

## 7. Providers (Admin)

### GET /api/v1/providers

List enabled provider configurations.

**Auth:** `admin`

**Response 200:**
```json
[
  {
    "id": "...",
    "name": "prometheus-prod",
    "provider_type": "metrics",
    "is_enabled": true
  }
]
```

---

### POST /api/v1/providers

Create provider configuration record.

**Auth:** `admin`

**Request:**
```json
{
  "name": "prometheus-prod",
  "provider_type": "metrics",
  "config": {"url": "http://prometheus:9090"},
  "is_enabled": true
}
```

**Response 201:**
```json
{
  "id": "...",
  "name": "prometheus-prod"
}
```

**Note:** Runtime providers are configured via environment variables at startup in v1. DB entries are stored but not hot-reloaded.

---

## 8. Error Responses

| Status | Meaning |
|--------|---------|
| 400 | Validation error |
| 401 | Missing or invalid token |
| 403 | Insufficient role |
| 404 | Resource not found |
| 429 | Rate limit exceeded |
| 500 | Internal server error |

**Error body:**
```json
{
  "detail": "Human-readable message"
}
```

---

## 9. Response Headers

| Header | Description |
|--------|-------------|
| `X-Request-ID` | Correlation ID for logging |

---

## 10. Example: Full Investigation Flow

```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@incident.local","password":"admin123"}' \
  | jq -r .access_token)

# 2. Create incident
INCIDENT=$(curl -s -X POST http://localhost:8000/api/v1/incidents \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "API Error Rate > 12%",
    "severity": "critical",
    "alert_payload": {"service": "api"},
    "service_tags": ["api"]
  }')
INCIDENT_ID=$(echo $INCIDENT | jq -r .id)

# 3. Trigger investigation
curl -X POST "http://localhost:8000/api/v1/incidents/$INCIDENT_ID/investigate" \
  -H "Authorization: Bearer $TOKEN"

# 4. Stream progress (optional)
curl -N "http://localhost:8000/api/v1/incidents/$INCIDENT_ID/stream" \
  -H "Authorization: Bearer $TOKEN"

# 5. Get report
curl "http://localhost:8000/api/v1/incidents/$INCIDENT_ID/report" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 11. OpenAPI

Interactive docs available when API is running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 12. References

- [DEPLOYMENT.md](./DEPLOYMENT.md)
- [DDD.md](./DDD.md)
- `src/incident/api/routers/`
