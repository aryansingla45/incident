import os

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

os.environ.setdefault("ENVIRONMENT", "test")


@pytest.fixture(scope="session")
def database_url():
    return os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://incident:incident@localhost:5432/incident",
    )


@pytest.fixture(scope="session")
def postgres_available(database_url):
    import asyncio

    async def check():
        try:
            engine = create_async_engine(database_url, echo=False)
            async with engine.connect() as conn:
                await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
            await engine.dispose()
            return True
        except Exception:
            return False

    available = asyncio.run(check())
    if not available:
        pytest.skip("PostgreSQL not available at TEST_DATABASE_URL")
    return True
