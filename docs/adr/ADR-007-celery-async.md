# ADR-007: Celery for Async Investigations

**Status:** Accepted  
**Date:** 2026-07-11

## Context

A full investigation runs 12 agents, multiple external API calls, and LLM inference — often 1–5 minutes. This must not block HTTP request threads.

## Decision

Use **Celery** with Redis broker/backend:

- `run_investigation_task` — main investigation
- `ingest_document_task` — document indexing
- `reindex_document_task` — re-chunk/re-embed

API returns `{"status": "queued", "task_id": ...}` immediately.

**Test mode:** `CELERY_EAGER=true` runs investigation synchronously in the API handler.

## Consequences

**Positive:**
- Horizontal scaling via worker replicas
- Mature retry and ack semantics (`task_acks_late=True`)

**Negative:**
- Operational complexity (Redis + worker process)
- Worker currently hardcodes mock LLM (differs from API path)

## References

- `src/incident/workers/celery_app.py`
- `src/incident/workers/tasks.py`
- `src/incident/api/routers/investigations.py`
