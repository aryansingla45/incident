import os

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from incident.domain.incident import CreateIncident, IncidentSeverity, IncidentStatus
from incident.infrastructure.db.models import Base
from incident.infrastructure.db.repositories.incident_repository import IncidentRepository
from incident.infrastructure.db.repositories.workflow_repository import WorkflowRepository
from incident.domain.workflow import StepStatus, WorkflowStatus


@pytest.fixture(scope="session")
def database_url():
    return os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://incident:incident@localhost:5432/incident",
    )


@pytest_asyncio.fixture
async def db_session(database_url, postgres_available):
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session
        await session.commit()

    await engine.dispose()


@pytest.mark.asyncio
async def test_incident_crud(db_session):
    repo = IncidentRepository(db_session)
    incident = await repo.create(
        CreateIncident(
            title="API Error Rate > 12%",
            severity=IncidentSeverity.HIGH,
            alert_payload={"metric": "error_rate", "value": 0.15},
            service_tags=["api", "production"],
        )
    )
    assert incident.id is not None
    assert incident.title == "API Error Rate > 12%"

    fetched = await repo.get_by_id(incident.id)
    assert fetched is not None
    assert fetched.severity.value == "high"

    await repo.add_event(incident.id, "created", {"source": "test"})
    await repo.update_status(incident.id, IncidentStatus.INVESTIGATING)

    updated = await repo.get_by_id(incident.id)
    assert updated.status.value == "investigating"
    assert len(updated.events) == 1


@pytest.mark.asyncio
async def test_workflow_steps(db_session):
    incident_repo = IncidentRepository(db_session)
    workflow_repo = WorkflowRepository(db_session)

    incident = await incident_repo.create(
        CreateIncident(title="Test incident", severity=IncidentSeverity.MEDIUM)
    )
    workflow = await workflow_repo.create(incident.id)
    assert workflow.status.value == "pending"

    step = await workflow_repo.create_step(
        workflow.id, "metrics_agent", f"{workflow.id}:metrics_agent"
    )
    assert step.step_name == "metrics_agent"

    await workflow_repo.update_step(step.id, StepStatus.COMPLETED, output={"cpu": 85})
    await workflow_repo.update_status(workflow.id, WorkflowStatus.RUNNING)

    steps = await workflow_repo.list_steps(workflow.id)
    assert len(steps) == 1
    assert steps[0].status.value == "completed"

    existing = await workflow_repo.get_step_by_key(f"{workflow.id}:metrics_agent")
    assert existing is not None
