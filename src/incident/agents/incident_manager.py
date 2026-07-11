from datetime import datetime, timedelta, timezone

from incident.agents.base import AgentDeps, make_output, sanitize_prompt_input
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    incident = state.get("alert", {})
    title = sanitize_prompt_input(incident.get("title", "Unknown incident"))
    return make_output(
        "incident_manager",
        summary=f"Incident investigation initiated for: {title}",
        evidence=[{"incident_id": state.get("incident_id"), "status": "investigating"}],
    )
