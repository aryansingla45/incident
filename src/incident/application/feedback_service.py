import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.domain.incident import IncidentStatus
from incident.infrastructure.db.models import Conversation, Message
from incident.infrastructure.db.repositories.incident_repository import IncidentRepository


class FeedbackService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._incidents = IncidentRepository(session)

    async def submit_feedback(
        self,
        incident_id: uuid.UUID,
        user_id: uuid.UUID,
        content: str,
        rating: int | None = None,
        accept_report: bool = False,
    ) -> dict:
        incident = await self._incidents.get_by_id(incident_id)
        if incident is None:
            raise ValueError("Incident not found")

        result = await self._session.execute(
            select(Conversation).where(Conversation.incident_id == incident_id)
        )
        conversation = result.scalar_one_or_none()
        if conversation is None:
            conversation = Conversation(incident_id=incident_id)
            self._session.add(conversation)
            await self._session.flush()

        metadata: dict = {"user_id": str(user_id)}
        if rating is not None:
            metadata["rating"] = rating
        if accept_report:
            metadata["accept_report"] = True

        message = Message(
            conversation_id=conversation.id,
            role="user",
            content=content,
            metadata_=metadata,
        )
        self._session.add(message)

        await self._incidents.add_event(
            incident_id,
            "feedback_received",
            {"content": content, "rating": rating, "accept_report": accept_report},
        )

        if accept_report:
            await self._incidents.update_status(incident_id, IncidentStatus.RESOLVED)

        await self._session.flush()
        return {
            "conversation_id": str(conversation.id),
            "message_id": str(message.id),
            "status": incident.status.value if not accept_report else IncidentStatus.RESOLVED.value,
        }
