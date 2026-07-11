"""Google Cloud Logging provider using the Logging API v2."""

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx

from incident.config import get_settings
from incident.infrastructure.providers.base import LogCluster, LogLine, LogResult, LogsProvider

logger = logging.getLogger(__name__)

ERROR_PATTERNS = [
    re.compile(r"(?i)(error|exception|fatal|panic|failed)"),
    re.compile(r"(?i)(stacktrace|traceback)"),
]


class GoogleCloudLoggingProvider(LogsProvider):
    """Query logs from Google Cloud Logging."""

    def __init__(
        self,
        project_id: str | None = None,
        credentials_path: str | None = None,
        default_filter: str | None = None,
    ) -> None:
        settings = get_settings()
        self._project_id = project_id or settings.gcp_project_id
        self._credentials_path = credentials_path or settings.google_application_credentials
        self._default_filter = default_filter or settings.gcp_log_filter
        self._token: str | None = None
        self._token_expiry: datetime | None = None

    async def _get_access_token(self) -> str:
        if self._token and self._token_expiry and datetime.now(timezone.utc) < self._token_expiry:
            return self._token

        creds_path = self._credentials_path or __import__("os").environ.get(
            "GOOGLE_APPLICATION_CREDENTIALS", ""
        )
        if not creds_path or not Path(creds_path).exists():
            raise RuntimeError(
                "GCP credentials not configured. Set GOOGLE_APPLICATION_CREDENTIALS "
                "or google_application_credentials in settings."
            )

        from google.oauth2 import service_account
        from google.auth.transport.requests import Request

        credentials = service_account.Credentials.from_service_account_file(
            creds_path,
            scopes=["https://www.googleapis.com/auth/logging.read"],
        )
        credentials.refresh(Request())
        self._token = credentials.token
        self._token_expiry = credentials.expiry
        return self._token

    async def query_logs(
        self, service: str, start: datetime, end: datetime, level: str = "error"
    ) -> LogResult:
        if not self._project_id:
            return LogResult(summary="GCP project ID not configured")

        filter_parts = [
            f'timestamp >= "{start.isoformat()}"',
            f'timestamp <= "{end.isoformat()}"',
            f'(textPayload:"{service}" OR jsonPayload.service="{service}" '
            f'OR labels.service="{service}" OR resource.labels.container_name="{service}")',
        ]
        if level == "error":
            filter_parts.append('severity >= "ERROR"')
        if self._default_filter:
            filter_parts.append(f"({self._default_filter})")

        filter_str = " AND ".join(filter_parts)
        token = await self._get_access_token()

        url = f"https://logging.googleapis.com/v2/entries:list"
        payload = {
            "resourceNames": [f"projects/{self._project_id}"],
            "filter": filter_str,
            "orderBy": "timestamp desc",
            "pageSize": 500,
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            data = response.json()

        lines: list[LogLine] = []
        clusters: dict[str, LogCluster] = {}

        for entry in data.get("entries", []):
            ts_str = entry.get("timestamp", "")
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00")) if ts_str else datetime.now(timezone.utc)
            severity = entry.get("severity", "DEFAULT")
            message = entry.get("textPayload") or ""
            if not message and entry.get("jsonPayload"):
                message = json.dumps(entry["jsonPayload"])[:2000]
            if not message:
                continue

            lines.append(
                LogLine(
                    timestamp=ts,
                    level=severity,
                    message=message[:2000],
                    source="gcp-logging",
                    metadata={"log_name": entry.get("logName", "")},
                )
            )

            # Simple clustering by first 80 chars
            pattern = message[:80].strip()
            if pattern not in clusters:
                clusters[pattern] = LogCluster(
                    cluster_id=f"gcp-{len(clusters)}",
                    pattern=pattern,
                    count=0,
                    sample_messages=[],
                )
            clusters[pattern].count += 1
            if len(clusters[pattern].sample_messages) < 3:
                clusters[pattern].sample_messages.append(message[:200])

        cluster_list = sorted(clusters.values(), key=lambda c: c.count, reverse=True)[:20]
        summary = f"Retrieved {len(lines)} log entries from GCP Logging ({len(cluster_list)} clusters)"
        return LogResult(lines=lines[:200], clusters=cluster_list, summary=summary)
