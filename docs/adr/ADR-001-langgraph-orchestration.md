# ADR-001: LangGraph for Multi-Agent Orchestration

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Incident investigation requires orchestrating 12 specialized agents with parallel evidence collection, conditional routing, retries, and state persistence. Options considered: custom asyncio orchestration, Celery chains, LangChain agents, LangGraph.

## Decision

Use **LangGraph** `StateGraph` with:

- Typed `InvestigationState` with `operator.or_` reducer for `agent_outputs`
- Fan-out from `planner` to 7 collector agents in parallel
- Fan-in to `rag_assembly` before sequential analysis agents
- Compiled graph invoked via `graph.ainvoke(state)`

## Consequences

**Positive:**
- Declarative graph definition; easy to extend with new nodes
- Built-in parallel execution for collectors
- State merging for concurrent agent outputs

**Negative:**
- Must avoid writing single-value fields (`current_step`) from parallel nodes
- LangGraph version upgrades may change behavior
- Learning curve for team unfamiliar with graph-based orchestration

## References

- `src/incident/graph/investigation_graph.py`
- `src/incident/graph/state.py`
