import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from incident.agents.base import AgentDeps
from incident.domain.workflow import WorkflowStatus
from incident.graph.investigation_graph import run_investigation
from incident.graph.state import InvestigationState
from incident.infrastructure.db.repositories.incident_repository import IncidentRepository
from incident.infrastructure.db.repositories.workflow_repository import WorkflowRepository
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.infrastructure.llm.base import LLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry


class InvestigationService:
    def __init__(
        self,
        session: AsyncSession,
        providers: ProviderRegistry,
        llm: LLMProvider,
        embedder: EmbeddingProvider,
    ) -> None:
        self._session = session
        self._incident_repo = IncidentRepository(session)
        self._workflow_repo = WorkflowRepository(session)
        self._providers = providers
        self._llm = llm
        self._embedder = embedder

    async def run(self, incident_id: uuid.UUID) -> dict:
        incident = await self._incident_repo.get_by_id(incident_id)
        if incident is None:
            raise ValueError(f"Incident {incident_id} not found")

        workflow = await self._workflow_repo.create(incident_id)
        await self._workflow_repo.update_status(workflow.id, WorkflowStatus.RUNNING)

        state: InvestigationState = {
            "incident_id": str(incident_id),
            "workflow_id": str(workflow.id),
            "alert": {
                "title": incident.title,
                "service": incident.service_tags[0] if incident.service_tags else "api",
                **incident.alert_payload,
            },
            "context": {},
            "agent_outputs": {},
            "errors": [],
        }

        deps = AgentDeps(
            providers=self._providers,
            llm=self._llm,
            embedder=self._embedder,
            session=self._session,
            service=state["alert"].get("service", "api"),
        )

        result = await run_investigation(state, deps, self._workflow_repo)

        await self._workflow_repo.update_status(workflow.id, WorkflowStatus.COMPLETED)
        await self._workflow_repo.update_graph_state(workflow.id, dict(result))

        agent_outputs = result.get("agent_outputs", {})
        await self._incident_repo.update_agent_outputs(incident_id, agent_outputs)

        report = result.get("report", "")
        if not report:
            report_data = agent_outputs.get("report_generator", {}).get("evidence", [])
            if report_data and isinstance(report_data[0], dict):
                report = report_data[0].get("markdown", "")

        await self._incident_repo.save_report(
            incident_id,
            report,
            {"causes": result.get("root_causes", [])},
            {"actions": result.get("resolutions", [])},
        )

        for agent_name, output in agent_outputs.items():
            await self._incident_repo.add_event(
                incident_id,
                "agent_completed",
                output,
                agent_name=agent_name,
            )

        return result
