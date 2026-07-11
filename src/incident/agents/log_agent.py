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
        logs = await deps.providers.logs.query_logs(service, start, end)
        evidence = [
            {"cluster_id": c.cluster_id, "pattern": c.pattern, "count": c.count}
            for c in logs.clusters
        ]
        summary = logs.summary or f"Found {len(logs.lines)} log lines, {len(logs.clusters)} clusters"
        if logs.clusters and deps.llm:
            summary = await deps.llm.complete(
                f"Summarize these error clusters: {evidence}", system="You are an SRE log analyst."
            )
        return make_output("log_agent", summary=summary, evidence=evidence, confidence=0.85)
    except Exception as e:
        return make_output("log_agent", summary="", error=str(e))
