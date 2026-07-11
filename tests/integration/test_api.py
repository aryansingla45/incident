import uuid
from datetime import datetime, timezone

import bcrypt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from incident.api.auth import create_access_token
from incident.domain.incident import CreateIncident, IncidentSeverity
from incident.infrastructure.db.models import Base, User, UserRole
from incident.main import create_app


@pytest.fixture
async def test_app(database_url, postgres_available):
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
        admin = User(
            id=uuid.uuid4(),
            email="admin@test.local",
            hashed_password=hashed,
            role=UserRole.ADMIN,
        )
        session.add(admin)
        await session.commit()
        token = create_access_token(str(admin.id), UserRole.ADMIN)

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        client.headers["Authorization"] = f"Bearer {token}"
        yield client, session_factory

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_and_get_incident(test_app):
    client, _ = test_app
    response = await client.post(
        "/api/v1/incidents",
        json={
            "title": "API Error Rate > 12%",
            "severity": "high",
            "alert_payload": {"metric": "error_rate", "value": 0.15},
            "service_tags": ["api"],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "API Error Rate > 12%"

    incident_id = data["id"]
    get_response = await client.get(f"/api/v1/incidents/{incident_id}")
    assert get_response.status_code == 200


@pytest.mark.asyncio
async def test_login(database_url, postgres_available):
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        hashed = bcrypt.hashpw(b"testpass", bcrypt.gensalt()).decode()
        user = User(id=uuid.uuid4(), email="user@test.local", hashed_password=hashed, role=UserRole.SRE)
        session.add(user)
        await session.commit()

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/auth/token", json={"email": "user@test.local", "password": "testpass"})
        assert response.status_code == 200
        assert "access_token" in response.json()

    await engine.dispose()
