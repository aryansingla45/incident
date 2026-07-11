import json

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    root_causes = state.get("root_causes", state.get("agent_outputs", {}).get("root_cause_agent", {}).get("evidence", []))

    try:
        response = await deps.llm.complete(
            f"Suggest remediation steps for these root causes: {json.dumps(root_causes)}",
            system='Respond with JSON: {"resolutions": [{"action": "...", "why": "...", "expected_impact": "...", "risks": "...", "priority": 1}]}',
            json_mode=True,
        )
        data = json.loads(response)
        resolutions = data.get("resolutions", [])
        return make_output(
            "resolution_agent",
            summary=f"Suggested {len(resolutions)} remediation actions",
            evidence=resolutions,
            confidence=0.75,
        )
    except Exception as e:
        return make_output("resolution_agent", summary="", error=str(e))
