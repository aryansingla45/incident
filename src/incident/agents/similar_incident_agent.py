from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    title = alert.get("title", "")
    context = state.get("context", {})
    past_incidents = context.get("similar_incidents", [])

    evidence = [{"title": i.get("title"), "resolution": i.get("resolution")} for i in past_incidents]
    summary = f"Found {len(past_incidents)} similar historical incidents"
    if not past_incidents:
        summary = "No similar historical incidents found"

    return make_output(
        "similar_incident_agent",
        summary=summary,
        evidence=evidence,
        confidence=0.6 if past_incidents else 0.2,
    )
