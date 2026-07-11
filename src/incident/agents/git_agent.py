from datetime import datetime, timedelta, timezone

from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    repo = alert.get("repo", deps.repo or "org/repo")
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=4)

    try:
        result = await deps.providers.git.get_recent_changes(repo, start, end)
        evidence = [
            {
                "sha": c.sha[:8],
                "message": c.message,
                "author": c.author,
                "files": c.changed_files[:5],
            }
            for c in result.commits
        ]
        summary = result.summary or f"Found {len(result.commits)} commits in the last 4 hours"
        return make_output("git_agent", summary=summary, evidence=evidence, confidence=0.8)
    except Exception as e:
        return make_output("git_agent", summary="", error=str(e))
