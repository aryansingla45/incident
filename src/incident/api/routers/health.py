import logging
from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from incident.config import get_settings
from incident.infrastructure.db.session import async_session_factory

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """Liveness: process is running."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
async def ready() -> dict:
    """Readiness: dependencies are reachable."""
    settings = get_settings()
    checks: dict[str, dict] = {}
    all_ok = True

    # PostgreSQL
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        checks["postgres"] = {"status": "ok"}
    except Exception as e:
        checks["postgres"] = {"status": "error", "detail": str(e)[:200]}
        all_ok = False

    # Redis
    try:
        import redis

        r = redis.from_url(settings.redis_url, socket_connect_timeout=3)
        r.ping()
        checks["redis"] = {"status": "ok"}
    except Exception as e:
        checks["redis"] = {"status": "error", "detail": str(e)[:200]}
        all_ok = False

    # OpenAI configured (production)
    if settings.environment in ("production", "staging"):
        if settings.openai_api_key and settings.openai_api_key != "sk-...":
            checks["openai"] = {"status": "configured"}
        else:
            checks["openai"] = {"status": "error", "detail": "OPENAI_API_KEY not set"}
            all_ok = False

    # pgvector extension
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')")
            )
            has_vector = result.scalar()
        checks["pgvector"] = {"status": "ok" if has_vector else "error"}
        if not has_vector:
            all_ok = False
    except Exception as e:
        checks["pgvector"] = {"status": "error", "detail": str(e)[:200]}
        all_ok = False

    status_code = 200 if all_ok else 503
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_ok else "not_ready",
            "checks": checks,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
