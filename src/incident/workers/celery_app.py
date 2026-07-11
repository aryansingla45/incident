"""Placeholder celery app for phase 1 scaffolding."""

from celery import Celery

from incident.config import get_settings

settings = get_settings()

celery_app = Celery(
    "incident",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
)

celery_app.autodiscover_tasks(["incident.workers"])

from celery.signals import worker_process_init

from incident.workers import tasks  # noqa: F401, E402


@worker_process_init.connect
def init_worker(**_kwargs) -> None:
    from incident.infrastructure.providers.setup import configure_providers

    configure_providers()
