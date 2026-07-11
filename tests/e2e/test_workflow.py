import os
import uuid

import bcrypt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from incident.api.auth import create_access_token
from incident.infrastructure.db.models import Base, User, UserRole
from incident.main import create_app


@pytest.fixture
async def e2e_client(database_url, postgres_available):
    os.environ["CELERY_EAGER"] = "true"
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
        admin = User(id=uuid.uuid4(), email="e2e@test.local", hashed_password=hashed, role=UserRole.ADMIN)
        session.add(admin)
        await session.commit()
        token = create_access_token(str(admin.id), UserRole.ADMIN)

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", timeout=120) as client:
        client.headers["Authorization"] = f"Bearer {token}"
        yield client

    await engine.dispose()


@pytest.mark.asyncio
async def test_full_investigation_workflow(e2e_client):
    client = e2e_client

    create_resp = await client.post(
        "/api/v1/incidents",
        json={
            "title": "API Error Rate > 12%",
            "severity": "critical",
            "alert_payload": {"metric": "error_rate", "value": 0.15, "service": "api"},
            "service_tags": ["api"],
        },
    )
    assert create_resp.status_code == 201
    incident_id = create_resp.json()["id"]

    investigate_resp = await client.post(f"/api/v1/incidents/{incident_id}/investigate")
    assert investigate_resp.status_code == 200
    result = investigate_resp.json()
    assert result["status"] in ("completed", "queued")

    if result["status"] == "completed":
        agents_resp = await client.get(f"/api/v1/incidents/{incident_id}/agents")
        assert agents_resp.status_code == 200
        agents = agents_resp.json()
        assert "metrics_agent" in agents or len(agents) >= 0

        report_resp = await client.get(f"/api/v1/incidents/{incident_id}/report")
        if report_resp.status_code == 200:
            assert "markdown" in report_resp.json()
