import json

from incident.agents.base import AgentDeps, make_output, sanitize_prompt_input
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    outputs = state.get("agent_outputs", {})
    evidence_summary = json.dumps({k: v.get("summary", "") for k, v in outputs.items()}, indent=2)
    prompt = sanitize_prompt_input(
        f"Based on this investigation evidence, identify probable root causes:\n{evidence_summary}"
    )

    try:
        response = await deps.llm.complete(
            prompt,
            system="You are an expert SRE. Respond with JSON: "
            '{"causes": [{"description": "...", "confidence": 0.0-1.0, "reasoning": "...", "affected_services": []}]}',
            json_mode=True,
        )
        data = json.loads(response)
        causes = data.get("causes", [])
        top_confidence = max((c.get("confidence", 0) for c in causes), default=0)
        return make_output(
            "root_cause_agent",
            summary=f"Identified {len(causes)} probable root causes",
            evidence=causes,
            confidence=top_confidence,
        )
    except Exception as e:
        return make_output("root_cause_agent", summary="", error=str(e))
