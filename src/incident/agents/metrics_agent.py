from datetime import datetime, timedelta, timezone

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    service = alert.get("service", deps.service)
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=1)

    try:
        metrics = await deps.providers.metrics.get_standard_metrics(service, start, end)
        evidence = [
            {"metric": m.name, "query": m.query, "points": len(m.data_points)}
            for m in metrics
        ]
        return make_output(
            "metrics_agent",
            summary=f"Retrieved {len(metrics)} metric series for {service}",
            evidence=evidence,
            confidence=0.9 if metrics else 0.3,
        )
    except Exception as e:
        return make_output("metrics_agent", summary="", error=str(e))
