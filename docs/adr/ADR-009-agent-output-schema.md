# ADR-009: Standardized AgentOutput Schema

**Status:** Accepted  
**Date:** 2026-07-11

## Context

12 agents produce heterogeneous evidence. Downstream storage, API responses, and report generation need a uniform shape.

## Decision

All agents return `AgentOutput` (Pydantic):

```python
agent_name: str
success: bool
summary: str
evidence: list[dict]
citations: list[str]
confidence: float | None
error: str | None
metadata: dict
completed_at: datetime | None
```

Persisted as:
- `incidents.agent_outputs` (JSONB map by agent name)
- `workflow_steps.output` (per step)
- `incident_events.payload` (on completion)

## Consequences

**Positive:**
- Consistent API and timeline views
- Easy to add new agents without schema migrations

**Negative:**
- `evidence` is loosely typed (`list[dict]`)
- Report generator must handle varying evidence shapes

## References

- `src/incident/domain/workflow.py`
- `src/incident/agents/base.py`
