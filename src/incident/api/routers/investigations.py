import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from incident.api.deps import get_db, get_embedder, get_llm, get_providers, require_role
from incident.application.incident_service import IncidentService
from incident.application.investigation_service import InvestigationService
from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.infrastructure.llm.base import LLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry

router = APIRouter(prefix="/api/v1/incidents", tags=["investigations"])


async def _run_investigation_task(
    incident_id: uuid.UUID,
    session_factory,
    providers: ProviderRegistry,
    llm: LLMProvider,
    embedder: EmbeddingProvider,
):
    async with session_factory() as session:
        service = InvestigationService(session, providers, llm, embedder)
        await service.run(incident_id)
        await session.commit()


@router.post("/{incident_id}/investigate")
async def trigger_investigation(
    incident_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    providers: ProviderRegistry = Depends(get_providers),
    llm: LLMProvider = Depends(get_llm),
    embedder: EmbeddingProvider = Depends(get_embedder),
    user: User = Depends(require_role(UserRole.SRE, UserRole.ADMIN)),
):
    from incident.infrastructure.db.session import async_session_factory

    service = IncidentService(session)
    incident = await service.get_incident(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    await service.mark_investigating(incident_id)

    # Run synchronously in dev/test; Celery handles in production
    import os
    if os.getenv("CELERY_EAGER", "false").lower() == "true":
        inv_service = InvestigationService(session, providers, llm, embedder)
        result = await inv_service.run(incident_id)
        return {"status": "completed", "incident_id": str(incident_id), "result": result}

    from incident.workers.tasks import run_investigation_task
    task = run_investigation_task.delay(str(incident_id))
    return {"status": "queued", "incident_id": str(incident_id), "task_id": task.id}
