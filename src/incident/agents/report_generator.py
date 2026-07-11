from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    title = alert.get("title", "Incident")
    outputs = state.get("agent_outputs", {})
    root_causes = state.get("root_causes", outputs.get("root_cause_agent", {}).get("evidence", []))
    resolutions = state.get("resolutions", outputs.get("resolution_agent", {}).get("evidence", []))

    timeline = [
        {"agent": name, "summary": out.get("summary", "")}
        for name, out in outputs.items()
    ]

    markdown = f"""# Incident Report: {title}

## Executive Summary
Investigation completed for incident: {title}

## Timeline
"""
    for event in timeline:
        markdown += f"- **{event['agent']}**: {event['summary']}\n"

    markdown += "\n## Root Causes\n"
    for i, cause in enumerate(root_causes, 1):
        if isinstance(cause, dict):
            markdown += f"{i}. {cause.get('description', cause)} (confidence: {cause.get('confidence', 'N/A')})\n"

    markdown += "\n## Recommended Actions\n"
    for i, res in enumerate(resolutions, 1):
        if isinstance(res, dict):
            markdown += f"{i}. **{res.get('action', res)}** - {res.get('why', '')}\n"

    markdown += "\n## Next Steps\n- Review findings with on-call team\n- Implement recommended actions\n- Schedule postmortem if needed\n"

    return make_output(
        "report_generator",
        summary="Incident report generated",
        evidence=[{"markdown": markdown, "timeline": timeline}],
        confidence=0.9,
    )
