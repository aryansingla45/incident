# ADR-003: Workflow Step Idempotency Keys

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Agent steps may fail transiently (network, rate limits). Celery retries and manual re-investigation must not duplicate work or produce inconsistent state.

## Decision

Each workflow step has a unique `idempotency_key`:

```
{workflow_id}:{agent_name}
```

Before executing an agent:
1. Look up step by key
2. If `status == completed`, return cached `output`
3. Otherwise create/update step and execute

## Consequences

**Positive:**
- Safe Celery retries
- Auditable per-step history in `workflow_steps`
- Partial investigation results preserved on failure

**Negative:**
- Re-running investigation creates new workflow (new keys)
- Step output stored as JSONB (no schema enforcement at DB level)

## References

- `src/incident/graph/investigation_graph.py` — `_run_agent_with_retry`
- `workflow_steps` table in `001_initial_schema.py`
