from incident.agents.base import AgentDeps, make_output
from incident.domain.workflow import AgentOutput
from incident.graph.state import InvestigationState


async def run(state: InvestigationState, deps: AgentDeps) -> AgentOutput:
    alert = state.get("alert", {})
    title = alert.get("title", "Incident")
    report = state.get("agent_outputs", {}).get("report_generator", {})
    markdown = ""
    for item in report.get("evidence", []):
        if isinstance(item, dict) and "markdown" in item:
            markdown = item["markdown"]
            break

    evidence = []
    try:
        slack_result = await deps.providers.notification.send(
            "#incidents",
            f"Incident Investigation Complete: {title}\n\n{markdown[:500]}...",
        )
        evidence.append({"channel": "slack", "success": slack_result.success})

        jira_result = await deps.providers.ticketing.create_ticket(
            title=f"[Incident] {title}",
            description=markdown,
        )
        evidence.append({
            "ticket_key": jira_result.ticket_key,
            "ticket_url": jira_result.ticket_url,
            "success": jira_result.success,
        })

        return make_output(
            "notification_agent",
            summary="Notifications sent to Slack and Jira",
            evidence=evidence,
            confidence=1.0,
        )
    except Exception as e:
        return make_output("notification_agent", summary="", evidence=evidence, error=str(e))
