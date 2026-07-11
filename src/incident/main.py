from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from incident.api.middleware.request_id import RequestIdMiddleware
from incident.api.routers import auth, documents, health, incidents, investigations, metrics, streaming
from incident.config import Settings, get_settings
from incident.infrastructure.observability.logging import setup_logging
from incident.infrastructure.providers.setup import configure_providers
from incident.infrastructure.startup import validate_production_settings

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    validate_production_settings()
    configure_providers()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIdMiddleware)

    app.include_router(health.router)
    app.include_router(metrics.router)
    app.include_router(auth.router)
    app.include_router(auth.providers_router)
    app.include_router(incidents.router)
    app.include_router(investigations.router)
    app.include_router(streaming.router)
    app.include_router(documents.router)

    from incident.infrastructure.observability.tracing import setup_tracing
    setup_tracing(app)

    return app


app = create_app()
