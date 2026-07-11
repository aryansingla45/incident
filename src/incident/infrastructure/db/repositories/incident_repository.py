import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from incident.domain.incident import CreateIncident, IncidentSeverity, IncidentStatus
from incident.infrastructure.db.models import (
    Incident,
    IncidentEvent,
    IncidentSeverity as DbSeverity,
    IncidentStatus as DbStatus,
)


class IncidentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, data: CreateIncident) -> Incident:
        incident = Incident(
            title=data.title,
            description=data.description,
            severity=DbSeverity(data.severity.value),
            alert_payload=data.alert_payload,
            service_tags=data.service_tags,
        )
        self._session.add(incident)
        await self._session.flush()
        await self._session.refresh(incident)
        return incident

    async def get_by_id(self, incident_id: uuid.UUID) -> Incident | None:
        result = await self._session.execute(
            select(Incident)
            .where(Incident.id == incident_id)
            .options(selectinload(Incident.events), selectinload(Incident.workflows))
        )
        return result.scalar_one_or_none()

    async def list_all(self, limit: int = 50, offset: int = 0) -> list[Incident]:
        result = await self._session.execute(
            select(Incident).order_by(Incident.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all())

    async def update_status(self, incident_id: uuid.UUID, status: IncidentStatus) -> Incident | None:
        incident = await self.get_by_id(incident_id)
        if incident is None:
            return None
        incident.status = DbStatus(status.value)
        await self._session.flush()
        return incident

    async def update_agent_outputs(self, incident_id: uuid.UUID, outputs: dict[str, Any]) -> Incident | None:
        incident = await self.get_by_id(incident_id)
        if incident is None:
            return None
        incident.agent_outputs = outputs
        await self._session.flush()
        return incident

    async def add_event(
        self,
        incident_id: uuid.UUID,
        event_type: str,
        payload: dict,
        agent_name: str | None = None,
    ) -> IncidentEvent:
        event = IncidentEvent(
            incident_id=incident_id,
            event_type=event_type,
            agent_name=agent_name,
            payload=payload,
        )
        self._session.add(event)
        await self._session.flush()
        return event

    async def save_report(
        self,
        incident_id: uuid.UUID,
        report_markdown: str,
        root_causes: dict,
        resolutions: dict,
    ) -> Incident | None:
        incident = await self.get_by_id(incident_id)
        if incident is None:
            return None
        incident.report_markdown = report_markdown
        incident.root_causes = root_causes
        incident.resolutions = resolutions
        await self._session.flush()
        return incident

    async def find_similar(
        self,
        query_text: str,
        exclude_id: uuid.UUID | None = None,
        limit: int = 5,
    ) -> list[dict]:
        from sqlalchemy import text

        params: dict = {"query": query_text, "limit": limit}
        exclude_clause = ""
        if exclude_id:
            exclude_clause = "AND id != :exclude_id"
            params["exclude_id"] = exclude_id

        try:
            sql = text(f"""
                SELECT id, title, severity, status, report_markdown, root_causes, resolutions,
                       ts_rank_cd(search_vector, plainto_tsquery('english', :query)) as rank
                FROM incidents
                WHERE search_vector @@ plainto_tsquery('english', :query)
                AND status IN ('resolved', 'closed')
                {exclude_clause}
                ORDER BY rank DESC
                LIMIT :limit
            """)
            result = await self._session.execute(sql, params)
            rows = result.fetchall()
            return [
                {
                    "incident_id": str(row.id),
                    "title": row.title,
                    "severity": row.severity,
                    "resolution": (row.resolutions or {}).get("actions", row.root_causes),
                    "report_excerpt": (row.report_markdown or "")[:500],
                    "rank": float(row.rank),
                }
                for row in rows
            ]
        except Exception:
            stmt = select(Incident).where(
                Incident.status.in_([IncidentStatus.RESOLVED, IncidentStatus.CLOSED])
            )
            if exclude_id:
                stmt = stmt.where(Incident.id != exclude_id)
            stmt = stmt.order_by(Incident.created_at.desc()).limit(limit)
            result = await self._session.execute(stmt)
            return [
                {
                    "incident_id": str(i.id),
                    "title": i.title,
                    "severity": i.severity.value,
                    "resolution": i.resolutions,
                    "report_excerpt": (i.report_markdown or "")[:500],
                }
                for i in result.scalars()
            ]
