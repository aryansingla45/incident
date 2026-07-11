from datetime import datetime, timezone

import pytest

from incident.infrastructure.providers.registry import ProviderRegistry, get_provider_registry
from incident.infrastructure.providers.stubs import StubMetricsProvider


@pytest.mark.asyncio
async def test_stub_metrics_provider():
    provider = StubMetricsProvider()
    now = datetime.now(timezone.utc)
    result = await provider.query_range("up", now, now)
    assert result.name == "stub"
    assert result.query == "up"

    metrics = await provider.get_standard_metrics("api", now, now)
    assert len(metrics) == 2
    assert metrics[0].name == "error_rate"


@pytest.mark.asyncio
async def test_provider_registry_defaults():
    registry = ProviderRegistry()
    now = datetime.now(timezone.utc)

    metrics = await registry.metrics.get_standard_metrics("api", now, now)
    assert len(metrics) >= 1

    logs = await registry.logs.query_logs("api", now, now)
    assert logs.summary

    k8s = await registry.kubernetes.investigate("default", "api", now, now)
    assert k8s.pods == []

    notify = await registry.notification.send("#incidents", "test")
    assert notify.success

    ticket = await registry.ticketing.create_ticket("Incident", "Description")
    assert ticket.ticket_key == "INC-STUB-1"


def test_get_provider_registry_singleton():
    r1 = get_provider_registry()
    r2 = get_provider_registry()
    assert r1 is r2
