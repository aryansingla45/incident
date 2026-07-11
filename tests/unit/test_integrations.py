import os

import pytest
import respx
from datetime import datetime, timezone
from httpx import Response

from incident.infrastructure.providers.prometheus import PrometheusProvider


@pytest.mark.asyncio
@respx.mock
async def test_prometheus_query_range():
    respx.get("http://prometheus:9090/api/v1/query_range").mock(
        return_value=Response(
            200,
            json={
                "data": {
                    "result": [{
                        "metric": {"service": "api"},
                        "values": [[1700000000, "0.15"]],
                    }]
                }
            },
        )
    )
    provider = PrometheusProvider("http://prometheus:9090")
    now = datetime.now(timezone.utc)
    result = await provider.query_range('error_rate{service="api"}', now, now)
    assert result.query == 'error_rate{service="api"}'
    assert len(result.data_points) == 1
    assert result.data_points[0].value == 0.15
