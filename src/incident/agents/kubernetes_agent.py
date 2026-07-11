from datetime import datetime, timedelta, timezone

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    service = alert.get("service", deps.service)
    namespace = alert.get("namespace", deps.namespace)
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=1)

    try:
        result = await deps.providers.kubernetes.investigate(namespace, service, start, end)
        evidence = [
            {"type": "pod", "name": p.name, "status": p.status, "restarts": p.restarts}
            for p in result.pods
        ] + [
            {"type": "event", "reason": e.reason, "message": e.message}
            for e in result.events
        ]
        issues = result.issues or []
        summary = f"Found {len(result.pods)} pods, {len(result.events)} events"
        if issues:
            summary += f". Issues: {', '.join(issues)}"
        return make_output("kubernetes_agent", summary=summary, evidence=evidence, confidence=0.8)
    except Exception as e:
        return make_output("kubernetes_agent", summary="", error=str(e))
