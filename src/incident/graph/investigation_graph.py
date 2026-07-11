import asyncio
import logging
import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from langgraph.graph import END, START, StateGraph

from incident.agents import (
    deployment_agent,
    documentation_agent,
    git_agent,
    incident_manager,
    kubernetes_agent,
    log_agent,
    metrics_agent,
    notification_agent,
    report_generator,
    resolution_agent,
    root_cause_agent,
    similar_incident_agent,
)
from incident.agents.base import AgentDeps
from incident.domain.workflow import StepStatus, WorkflowStatus
from incident.graph.state import InvestigationState
from incident.infrastructure.db.repositories.workflow_repository import WorkflowRepository

logger = logging.getLogger(__name__)

COLLECTOR_AGENTS = [
    "metrics_agent",
    "log_agent",
    "kubernetes_agent",
    "deployment_agent",
    "git_agent",
    "documentation_agent",
    "similar_incident_agent",
]

AGENT_MODULES = {
    "incident_manager": incident_manager,
    "metrics_agent": metrics_agent,
    "log_agent": log_agent,
    "kubernetes_agent": kubernetes_agent,
    "deployment_agent": deployment_agent,
    "git_agent": git_agent,
    "documentation_agent": documentation_agent,
    "similar_incident_agent": similar_incident_agent,
    "root_cause_agent": root_cause_agent,
    "resolution_agent": resolution_agent,
    "report_generator": report_generator,
    "notification_agent": notification_agent,
}


def _parse_workflow_id(state: InvestigationState) -> uuid.UUID | None:
    raw = state.get("workflow_id")
    if not raw:
        return None
    try:
        return uuid.UUID(str(raw))
    except ValueError:
        return None


def plan_collectors(state: InvestigationState) -> list[str]:
    alert = state.get("alert", {})
    collectors = list(COLLECTOR_AGENTS)
    if alert.get("skip_docs"):
        collectors = [c for c in collectors if c != "documentation_agent"]
    return collectors


async def _run_agent_with_retry(
    agent_name: str,
    state: InvestigationState,
    deps: AgentDeps,
    workflow_repo: WorkflowRepository | None,
    workflow_id: uuid.UUID | None,
    max_retries: int = 3,
) -> dict:
    module = AGENT_MODULES[agent_name]
    idempotency_key = f"{workflow_id}:{agent_name}" if workflow_id else agent_name

    if workflow_repo and workflow_id:
        existing = await workflow_repo.get_step_by_key(idempotency_key)
        if existing and existing.status.value == "completed":
            return existing.output

        step = existing or await workflow_repo.create_step(workflow_id, agent_name, idempotency_key)
        await workflow_repo.update_step(step.id, StepStatus.RUNNING)

    last_error = None
    for attempt in range(max_retries):
        try:
            output = await module.run(state, deps)
            result = output.model_dump(mode="json")
            if workflow_repo and workflow_id:
                step = await workflow_repo.get_step_by_key(idempotency_key)
                if step:
                    await workflow_repo.update_step(step.id, StepStatus.COMPLETED, output=result)
            return result
        except Exception as e:
            last_error = str(e)
            logger.warning("Agent %s attempt %d failed: %s", agent_name, attempt + 1, e)
            await asyncio.sleep(2**attempt)

    result = {"agent_name": agent_name, "success": False, "error": last_error, "summary": ""}
    if workflow_repo and workflow_id:
        step = await workflow_repo.get_step_by_key(idempotency_key)
        if step:
            await workflow_repo.update_step(
                step.id, StepStatus.FAILED, output=result, error_message=last_error
            )
    return result


def make_node(
    agent_name: str,
    deps: AgentDeps,
    workflow_repo: WorkflowRepository | None = None,
) -> Callable[[InvestigationState], Coroutine[Any, Any, dict]]:
    async def node(state: InvestigationState) -> dict:
        workflow_id = _parse_workflow_id(state)
        result = await _run_agent_with_retry(agent_name, state, deps, workflow_repo, workflow_id)
        update: dict[str, Any] = {"agent_outputs": {agent_name: result}}

        if agent_name == "root_cause_agent":
            update["root_causes"] = result.get("evidence", [])
        elif agent_name == "resolution_agent":
            update["resolutions"] = result.get("evidence", [])
        elif agent_name == "report_generator":
            evidence = result.get("evidence", [])
            if evidence and isinstance(evidence[0], dict):
                update["report"] = evidence[0].get("markdown", "")

        if agent_name not in COLLECTOR_AGENTS:
            update["current_step"] = agent_name

        return update

    return node


async def planner_node(state: InvestigationState) -> dict:
    collectors = plan_collectors(state)
    return {"collectors_to_run": collectors, "current_step": "planner"}


async def rag_assembly_node(state: InvestigationState) -> dict:
    outputs = state.get("agent_outputs", {})
    context = {
        "metrics": outputs.get("metrics_agent", {}),
        "logs": outputs.get("log_agent", {}),
        "docs": outputs.get("documentation_agent", {}),
        "similar": outputs.get("similar_incident_agent", {}),
    }
    return {"context": context, "current_step": "rag_assembly"}


async def wait_for_feedback_node(state: InvestigationState) -> dict:
    return {"current_step": "wait_for_feedback", "awaiting_feedback": True}


async def store_investigation_node(state: InvestigationState) -> dict:
    return {"current_step": "store_investigation", "awaiting_feedback": True}


def build_investigation_graph(
    deps: AgentDeps,
    workflow_repo: WorkflowRepository | None = None,
) -> Any:
    graph = StateGraph(InvestigationState)

    graph.add_node("incident_manager", make_node("incident_manager", deps, workflow_repo))
    graph.add_node("planner", planner_node)
    graph.add_node("metrics_agent", make_node("metrics_agent", deps, workflow_repo))
    graph.add_node("log_agent", make_node("log_agent", deps, workflow_repo))
    graph.add_node("kubernetes_agent", make_node("kubernetes_agent", deps, workflow_repo))
    graph.add_node("deployment_agent", make_node("deployment_agent", deps, workflow_repo))
    graph.add_node("git_agent", make_node("git_agent", deps, workflow_repo))
    graph.add_node("documentation_agent", make_node("documentation_agent", deps, workflow_repo))
    graph.add_node("similar_incident_agent", make_node("similar_incident_agent", deps, workflow_repo))
    graph.add_node("rag_assembly", rag_assembly_node)
    graph.add_node("root_cause_agent", make_node("root_cause_agent", deps, workflow_repo))
    graph.add_node("resolution_agent", make_node("resolution_agent", deps, workflow_repo))
    graph.add_node("report_generator", make_node("report_generator", deps, workflow_repo))
    graph.add_node("notification_agent", make_node("notification_agent", deps, workflow_repo))
    graph.add_node("wait_for_feedback", wait_for_feedback_node)
    graph.add_node("store_investigation", store_investigation_node)

    graph.add_edge(START, "incident_manager")
    graph.add_edge("incident_manager", "planner")

    for collector in COLLECTOR_AGENTS:
        graph.add_edge("planner", collector)
        graph.add_edge(collector, "rag_assembly")

    graph.add_edge("rag_assembly", "root_cause_agent")
    graph.add_edge("root_cause_agent", "resolution_agent")
    graph.add_edge("resolution_agent", "report_generator")
    graph.add_edge("report_generator", "notification_agent")
    graph.add_edge("notification_agent", "wait_for_feedback")
    graph.add_edge("wait_for_feedback", "store_investigation")
    graph.add_edge("store_investigation", END)

    return graph.compile()


async def run_investigation(
    state: InvestigationState,
    deps: AgentDeps,
    workflow_repo: WorkflowRepository | None = None,
) -> InvestigationState:
    graph = build_investigation_graph(deps, workflow_repo)
    result = await graph.ainvoke(state)
    return result
