from incident.infrastructure.providers.base import (
    DeploymentProvider,
    DocumentationProvider,
    GitProvider,
    KubernetesProvider,
    LogsProvider,
    MetricsProvider,
    NotificationProvider,
    TicketingProvider,
)
from incident.infrastructure.providers.stubs import (
    StubDeploymentProvider,
    StubGitProvider,
    StubKubernetesProvider,
    StubLogsProvider,
    StubMetricsProvider,
    StubNotificationProvider,
    StubTicketingProvider,
)


class ProviderRegistry:
    def __init__(self) -> None:
        self._metrics: MetricsProvider = StubMetricsProvider()
        self._logs: LogsProvider = StubLogsProvider()
        self._kubernetes: KubernetesProvider = StubKubernetesProvider()
        self._deployment: DeploymentProvider = StubDeploymentProvider()
        self._git: GitProvider = StubGitProvider()
        self._notification: NotificationProvider = StubNotificationProvider()
        self._ticketing: TicketingProvider = StubTicketingProvider()
        self._documentation: DocumentationProvider | None = None

    @property
    def metrics(self) -> MetricsProvider:
        return self._metrics

    @property
    def logs(self) -> LogsProvider:
        return self._logs

    @property
    def kubernetes(self) -> KubernetesProvider:
        return self._kubernetes

    @property
    def deployment(self) -> DeploymentProvider:
        return self._deployment

    @property
    def git(self) -> GitProvider:
        return self._git

    @property
    def notification(self) -> NotificationProvider:
        return self._notification

    @property
    def ticketing(self) -> TicketingProvider:
        return self._ticketing

    @property
    def documentation(self) -> DocumentationProvider | None:
        return self._documentation

    def register_metrics(self, provider: MetricsProvider) -> None:
        self._metrics = provider

    def register_logs(self, provider: LogsProvider) -> None:
        self._logs = provider

    def register_kubernetes(self, provider: KubernetesProvider) -> None:
        self._kubernetes = provider

    def register_deployment(self, provider: DeploymentProvider) -> None:
        self._deployment = provider

    def register_git(self, provider: GitProvider) -> None:
        self._git = provider

    def register_notification(self, provider: NotificationProvider) -> None:
        self._notification = provider

    def register_ticketing(self, provider: TicketingProvider) -> None:
        self._ticketing = provider

    def register_documentation(self, provider: DocumentationProvider) -> None:
        self._documentation = provider


_registry: ProviderRegistry | None = None


def get_provider_registry() -> ProviderRegistry:
    global _registry
    if _registry is None:
        _registry = ProviderRegistry()
    return _registry
