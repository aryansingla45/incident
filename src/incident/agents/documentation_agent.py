import uuid

from incident.agents.base import AgentDeps, make_output
from incident.domain.rag import DocumentSearchQuery
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState
from incident.rag.retrieval.hybrid import HybridRetriever


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    service = alert.get("service", deps.service)
    query_text = alert.get("title", "incident troubleshooting")

    session = deps.session
    if session is None or deps.embedder is None:
        return make_output(
            "documentation_agent",
            summary="Documentation search skipped (no session/embedder)",
            confidence=0.0,
        )

    try:
        retriever = HybridRetriever(session, deps.embedder)
        incident_id = None
        raw_id = state.get("incident_id")
        if raw_id:
            try:
                incident_id = uuid.UUID(str(raw_id))
            except ValueError:
                incident_id = None
        results = await retriever.search(
            DocumentSearchQuery(query=query_text, service_name=service, limit=5),
            incident_id=incident_id,
        )
        citations = [r.citation.citation_text for r in results]
        evidence = [{"content": r.content[:200], "score": r.score} for r in results]
        summary = f"Retrieved {len(results)} relevant documentation chunks"
        return make_output(
            "documentation_agent",
            summary=summary,
            evidence=evidence,
            citations=citations,
            confidence=0.7 if results else 0.2,
        )
    except Exception as e:
        return make_output("documentation_agent", summary="", error=str(e))
