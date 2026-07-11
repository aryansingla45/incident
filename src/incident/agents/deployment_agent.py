from datetime import datetime, timedelta, timezone

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    service = alert.get("service", deps.service)
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=4)

    try:
        result = await deps.providers.deployment.get_recent_deployments(service, start, end)
        evidence = [
            {
                "service": d.service_name,
                "version": d.version,
                "image": d.image,
                "deployed_at": d.deployed_at.isoformat(),
            }
            for d in result.deployments
        ]
        summary = f"Found {len(result.deployments)} recent deployments for {service}"
        return make_output("deployment_agent", summary=summary, evidence=evidence, confidence=0.85)
    except Exception as e:
        return make_output("deployment_agent", summary="", error=str(e))
