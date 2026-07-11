import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from incident.domain.incident import CreateIncident, IncidentStatus
from incident.infrastructure.db.repositories.incident_repository import IncidentRepository


class IncidentService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = IncidentRepository(session)

    async def create_incident(self, data: CreateIncident):
        incident = await self._repo.create(data)
        await self._repo.add_event(
            incident.id, "incident_created", {"title": data.title}
        )
        return incident

    async def get_incident(self, incident_id: uuid.UUID):
        return await self._repo.get_by_id(incident_id)

    async def list_incidents(self, limit: int = 50, offset: int = 0):
        return await self._repo.list_all(limit, offset)

    async def get_timeline(self, incident_id: uuid.UUID):
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            return []
        return incident.events

    async def get_agent_outputs(self, incident_id: uuid.UUID):
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            return {}
        return incident.agent_outputs

    async def get_report(self, incident_id: uuid.UUID):
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            return None
        return incident.report_markdown

    async def mark_investigating(self, incident_id: uuid.UUID):
        return await self._repo.update_status(incident_id, IncidentStatus.INVESTIGATING)
