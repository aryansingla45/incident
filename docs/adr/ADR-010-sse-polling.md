# ADR-010: SSE via Incident Events Polling

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Clients need real-time investigation progress. Options: WebSockets, Redis pub/sub, SSE with DB polling.

## Decision

Implement **Server-Sent Events** at `GET /api/v1/incidents/{id}/stream`:

- Poll `incident_events` every 2 seconds
- Emit new events as SSE `event` + `data` JSON
- Stop after 120 iterations (~4 minutes) with `complete` event
- No Redis pub/sub or WebSocket server required

## Consequences

**Positive:**
- Simple implementation; works through standard HTTP proxies
- Events already persisted for timeline API

**Negative:**
- 2s latency; not true real-time
- Polling loads database under many concurrent streams
- Does not push mid-agent progress (only on `add_event`)

## References

- `src/incident/api/routers/streaming.py`
