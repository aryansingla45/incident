from datetime import datetime

import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import MetricDataPoint, MetricResult, MetricsProvider


class PrometheusProvider(MetricsProvider):
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or get_settings().prometheus_url).rstrip("/")

    async def query_range(
        self, query: str, start: datetime, end: datetime, step: str = "1m"
    ) -> MetricResult:
        params = {
            "query": query,
            "start": start.timestamp(),
            "end": end.timestamp(),
            "step": step,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self._base_url}/api/v1/query_range", params=params)
            response.raise_for_status()
            data = response.json()

        points = []
        for series in data.get("data", {}).get("result", []):
            metric_labels = series.get("metric", {})
            for ts, value in series.get("values", []):
                points.append(
                    MetricDataPoint(
                        timestamp=datetime.fromtimestamp(ts),
                        value=float(value),
                        labels=metric_labels,
                    )
                )
        return MetricResult(name=query, query=query, data_points=points)

    async def get_standard_metrics(
        self, service: str, start: datetime, end: datetime
    ) -> list[MetricResult]:
        queries = {
            "error_rate": f'sum(rate(http_requests_total{{service="{service}",status=~"5.."}}[5m])) / sum(rate(http_requests_total{{service="{service}"}}[5m]))',
            "latency_p99": f'histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket{{service="{service}"}}[5m])) by (le))',
            "cpu": f'avg(rate(container_cpu_usage_seconds_total{{pod=~"{service}.*"}}[5m]))',
            "memory": f'avg(container_memory_usage_bytes{{pod=~"{service}.*"}})',
            "throughput": f'sum(rate(http_requests_total{{service="{service}"}}[5m]))',
        }
        results = []
        for name, query in queries.items():
            try:
                result = await self.query_range(query, start, end)
                result.name = name
                results.append(result)
            except Exception:
                results.append(MetricResult(name=name, query=query))
        return results
