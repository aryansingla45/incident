import uuid

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState
from incident.infrastructure.db.repositories.incident_repository import IncidentRepository


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    title = alert.get("title", "")
    description = alert.get("description", "")
    query_text = f"{title} {description}".strip() or "incident"

    incident_id_raw = state.get("incident_id")
    exclude_id = None
    if incident_id_raw:
        try:
            exclude_id = uuid.UUID(str(incident_id_raw))
        except ValueError:
            exclude_id = None

    if deps.session is None:
        return make_output(
            "similar_incident_agent",
            summary="Similar incident search skipped (no database session)",
            confidence=0.0,
        )

    try:
        repo = IncidentRepository(deps.session)
        past_incidents = await repo.find_similar(query_text, exclude_id=exclude_id, limit=5)
        evidence = [
            {
                "title": i.get("title"),
                "incident_id": i.get("incident_id"),
                "resolution": i.get("resolution"),
                "report_excerpt": i.get("report_excerpt"),
            }
            for i in past_incidents
        ]
        summary = f"Found {len(past_incidents)} similar historical incidents"
        if not past_incidents:
            summary = "No similar historical incidents found"
        return make_output(
            "similar_incident_agent",
            summary=summary,
            evidence=evidence,
            confidence=0.75 if past_incidents else 0.2,
        )
    except Exception as e:
        return make_output("similar_incident_agent", summary="", error=str(e))
