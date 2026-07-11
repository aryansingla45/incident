"""Loki logs provider for Grafana Loki deployments."""

import logging
from datetime import datetime, timezone

import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import LogCluster, LogLine, LogResult, LogsProvider

logger = logging.getLogger(__name__)


class LokiLogsProvider(LogsProvider):
    def __init__(self, base_url: str | None = None, default_query: str | None = None) -> None:
        settings = get_settings()
        self._base_url = (base_url or settings.loki_url).rstrip("/")
        self._default_query = default_query or settings.loki_query

    async def query_logs(
        self, service: str, start: datetime, end: datetime, level: str = "error"
    ) -> LogResult:
        if not self._base_url:
            return LogResult(summary="Loki URL not configured")

        start_ns = int(start.timestamp() * 1e9)
        end_ns = int(end.timestamp() * 1e9)
        query = self._default_query.replace("{service}", service)
        if level == "error" and "|=" not in query:
            query = f'{query} |= "error"'

        params = {
            "query": query,
            "start": start_ns,
            "end": end_ns,
            "limit": 500,
            "direction": "backward",
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(
                f"{self._base_url}/loki/api/v1/query_range",
                params=params,
            )
            response.raise_for_status()
            data = response.json()

        lines: list[LogLine] = []
        clusters: dict[str, LogCluster] = {}

        for stream in data.get("data", {}).get("result", []):
            labels = stream.get("stream", {})
            for value in stream.get("values", []):
                ts_ns, message = value[0], value[1]
                ts = datetime.fromtimestamp(int(ts_ns) / 1e9, tz=timezone.utc)
                lines.append(
                    LogLine(
                        timestamp=ts,
                        level=labels.get("level", "unknown"),
                        message=message[:2000],
                        source="loki",
                        metadata=labels,
                    )
                )
                pattern = message[:80].strip()
                if pattern not in clusters:
                    clusters[pattern] = LogCluster(
                        cluster_id=f"loki-{len(clusters)}",
                        pattern=pattern,
                        count=0,
                        sample_messages=[],
                    )
                clusters[pattern].count += 1
                if len(clusters[pattern].sample_messages) < 3:
                    clusters[pattern].sample_messages.append(message[:200])

        cluster_list = sorted(clusters.values(), key=lambda c: c.count, reverse=True)[:20]
        return LogResult(
            lines=lines[:200],
            clusters=cluster_list,
            summary=f"Retrieved {len(lines)} lines from Loki ({len(cluster_list)} clusters)",
        )
