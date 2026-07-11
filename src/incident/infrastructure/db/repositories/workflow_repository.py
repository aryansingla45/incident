import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from incident.domain.workflow import StepStatus, WorkflowStatus
from incident.infrastructure.db.models import (
    StepStatus as DbStepStatus,
    Workflow,
    WorkflowStatus as DbWorkflowStatus,
    WorkflowStep,
)


class WorkflowRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, incident_id: uuid.UUID) -> Workflow:
        workflow = Workflow(incident_id=incident_id, status=DbWorkflowStatus.PENDING)
        self._session.add(workflow)
        await self._session.flush()
        await self._session.refresh(workflow)
        return workflow

    async def get_by_id(self, workflow_id: uuid.UUID) -> Workflow | None:
        result = await self._session.execute(select(Workflow).where(Workflow.id == workflow_id))
        return result.scalar_one_or_none()

    async def get_active_for_incident(self, incident_id: uuid.UUID) -> Workflow | None:
        result = await self._session.execute(
            select(Workflow)
            .where(Workflow.incident_id == incident_id)
            .where(Workflow.status.in_([DbWorkflowStatus.PENDING, DbWorkflowStatus.RUNNING]))
            .order_by(Workflow.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def update_status(self, workflow_id: uuid.UUID, status: WorkflowStatus) -> Workflow | None:
        workflow = await self.get_by_id(workflow_id)
        if workflow is None:
            return None
        workflow.status = DbWorkflowStatus(status.value)
        await self._session.flush()
        return workflow

    async def update_graph_state(self, workflow_id: uuid.UUID, state: dict) -> Workflow | None:
        workflow = await self.get_by_id(workflow_id)
        if workflow is None:
            return None
        workflow.graph_state = state
        await self._session.flush()
        return workflow

    async def create_step(
        self,
        workflow_id: uuid.UUID,
        step_name: str,
        idempotency_key: str,
    ) -> WorkflowStep:
        step = WorkflowStep(
            workflow_id=workflow_id,
            step_name=step_name,
            idempotency_key=idempotency_key,
            status=DbStepStatus.PENDING,
        )
        self._session.add(step)
        await self._session.flush()
        return step

    async def get_step_by_key(self, idempotency_key: str) -> WorkflowStep | None:
        result = await self._session.execute(
            select(WorkflowStep).where(WorkflowStep.idempotency_key == idempotency_key)
        )
        return result.scalar_one_or_none()

    async def update_step(
        self,
        step_id: uuid.UUID,
        status: StepStatus,
        output: dict | None = None,
        error_message: str | None = None,
    ) -> WorkflowStep | None:
        result = await self._session.execute(select(WorkflowStep).where(WorkflowStep.id == step_id))
        step = result.scalar_one_or_none()
        if step is None:
            return None
        step.status = DbStepStatus(status.value)
        if output is not None:
            step.output = output
        if error_message is not None:
            step.error_message = error_message
        await self._session.flush()
        return step

    async def list_steps(self, workflow_id: uuid.UUID) -> list[WorkflowStep]:
        result = await self._session.execute(
            select(WorkflowStep).where(WorkflowStep.workflow_id == workflow_id)
        )
        return list(result.scalars().all())
