from datetime import datetime

from incident.infrastructure.providers.base import (
    DeploymentProvider,
    DeploymentResult,
    GitProvider,
    GitResult,
    KubernetesProvider,
    KubernetesResult,
    LogsProvider,
    LogResult,
    MetricsProvider,
    MetricResult,
    NotificationProvider,
    NotificationResult,
    TicketingProvider,
    TicketResult,
)


class StubMetricsProvider(MetricsProvider):
    async def query_range(
        self, query: str, start: datetime, end: datetime, step: str = "1m"
    ) -> MetricResult:
        return MetricResult(name="stub", query=query)

    async def get_standard_metrics(
        self, service: str, start: datetime, end: datetime
    ) -> list[MetricResult]:
        return [
            MetricResult(name="error_rate", query=f'error_rate{{service="{service}"}}'),
            MetricResult(name="latency_p99", query=f'latency_p99{{service="{service}"}}'),
        ]


class StubLogsProvider(LogsProvider):
    async def query_logs(
        self, service: str, start: datetime, end: datetime, level: str = "error"
    ) -> LogResult:
        return LogResult(summary=f"No logs configured for {service}")


class StubKubernetesProvider(KubernetesProvider):
    async def investigate(
        self, namespace: str, service: str, start: datetime, end: datetime
    ) -> KubernetesResult:
        return KubernetesResult()


class StubDeploymentProvider(DeploymentProvider):
    async def get_recent_deployments(
        self, service: str, start: datetime, end: datetime
    ) -> DeploymentResult:
        return DeploymentResult()


class StubGitProvider(GitProvider):
    async def get_recent_changes(
        self, repo: str, start: datetime, end: datetime
    ) -> GitResult:
        return GitResult()


class StubNotificationProvider(NotificationProvider):
    async def send(self, channel: str, message: str, metadata: dict | None = None) -> NotificationResult:
        return NotificationResult(success=True, channel=channel, message_id="stub-msg-1")


class StubTicketingProvider(TicketingProvider):
    async def create_ticket(
        self, title: str, description: str, metadata: dict | None = None
    ) -> TicketResult:
        return TicketResult(success=True, ticket_key="INC-STUB-1", ticket_url="https://jira.example/INC-STUB-1")
