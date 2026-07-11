import asyncio
import json
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from incident.api.deps import get_db, require_role
from incident.infrastructure.db.models import IncidentEvent, User, UserRole

router = APIRouter(prefix="/api/v1/incidents", tags=["streaming"])


@router.get("/{incident_id}/stream")
async def stream_investigation(
    incident_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(require_role(UserRole.VIEWER, UserRole.SRE, UserRole.ADMIN)),
):
    async def event_generator():
        last_count = 0
        for _ in range(120):
            result = await session.execute(
                select(IncidentEvent)
                .where(IncidentEvent.incident_id == incident_id)
                .order_by(IncidentEvent.created_at)
            )
            events = list(result.scalars().all())
            if len(events) > last_count:
                for event in events[last_count:]:
                    yield {
                        "event": event.event_type,
                        "data": json.dumps({
                            "agent": event.agent_name,
                            "payload": event.payload,
                            "created_at": event.created_at.isoformat(),
                        }),
                    }
                last_count = len(events)
            await asyncio.sleep(2)
        yield {"event": "complete", "data": json.dumps({"status": "done"})}

    return EventSourceResponse(event_generator())
