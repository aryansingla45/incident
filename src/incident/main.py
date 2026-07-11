from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from incident.api.middleware.request_id import RequestIdMiddleware
from incident.api.routers import health
from incident.config import Settings, get_settings
from incident.infrastructure.observability.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(RequestIdMiddleware)
    app.include_router(health.router)
    return app


app = create_app()
