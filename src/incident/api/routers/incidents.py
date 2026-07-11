import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.deps import get_db, require_role
from incident.application.audit_service import AuditService
from incident.application.incident_service import IncidentService
from incident.domain.incident import CreateIncident, IncidentSeverity, IncidentSummary
from incident.infrastructure.db.models import User, UserRole

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/api/v1/incidents", tags=["incidents"])


class CreateIncidentRequest(BaseModel):
    title: str
    description: str | None = None
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    alert_payload: dict = Field(default_factory=dict)
    service_tags: list[str] = Field(default_factory=list)


@router.post("", status_code=201)
@limiter.limit("30/minute")
async def create_incident(
    request: Request,
    body: CreateIncidentRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    incident = await service.create_incident(CreateIncident(**body.model_dump()))
    audit = AuditService(session)
    await audit.log(
        "incident_created",
        "incident",
        str(incident.id),
        user.id,
        {"title": body.title, "severity": body.severity.value},
    )
    return IncidentSummary.model_validate(incident)


@router.get("")
async def list_incidents(
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    incidents = await service.list_incidents(limit, offset)
    return [IncidentSummary.model_validate(i) for i in incidents]


@router.get("/{incident_id}")
async def get_incident(
    incident_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    incident = await service.get_incident(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {
        "id": incident.id,
        "title": incident.title,
        "status": incident.status.value,
        "severity": incident.severity.value,
        "service_tags": incident.service_tags,
        "agent_outputs": incident.agent_outputs,
        "created_at": incident.created_at,
    }


@router.get("/{incident_id}/timeline")
async def get_timeline(
    incident_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    events = await service.get_timeline(incident_id)
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "agent_name": e.agent_name,
            "payload": e.payload,
            "created_at": e.created_at,
        }
        for e in events
    ]


@router.get("/{incident_id}/agents")
async def get_agent_outputs(
    incident_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    outputs = await service.get_agent_outputs(incident_id)
    return outputs


@router.get("/{incident_id}/report")
async def get_report(
    incident_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    service = IncidentService(session)
    report = await service.get_report(incident_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"markdown": report}
