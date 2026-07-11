from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class MetricDataPoint:
    timestamp: datetime
    value: float
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class MetricResult:
    name: str
    query: str
    data_points: list[MetricDataPoint] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LogLine:
    timestamp: datetime
    level: str
    message: str
    source: str
    stacktrace: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LogCluster:
    cluster_id: str
    pattern: str
    count: int
    sample_messages: list[str] = field(default_factory=list)
    stacktraces: list[str] = field(default_factory=list)


@dataclass
class LogResult:
    lines: list[LogLine] = field(default_factory=list)
    clusters: list[LogCluster] = field(default_factory=list)
    summary: str = ""


@dataclass
class PodInfo:
    name: str
    namespace: str
    status: str
    restarts: int = 0
    node: str | None = None
    conditions: list[dict] = field(default_factory=list)


@dataclass
class K8sEvent:
    type: str
    reason: str
    message: str
    involved_object: str
    timestamp: datetime
    count: int = 1


@dataclass
class KubernetesResult:
    pods: list[PodInfo] = field(default_factory=list)
    events: list[K8sEvent] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


@dataclass
class DeploymentInfo:
    service_name: str
    version: str
    image: str | None
    deployed_at: datetime
    duration_seconds: int | None = None
    status: str = "success"
    changed_services: list[str] = field(default_factory=list)


@dataclass
class DeploymentResult:
    deployments: list[DeploymentInfo] = field(default_factory=list)
    rollbacks: list[DeploymentInfo] = field(default_factory=list)


@dataclass
class CommitInfo:
    sha: str
    message: str
    author: str
    timestamp: datetime
    changed_files: list[str] = field(default_factory=list)
    pr_number: int | None = None


@dataclass
class GitResult:
    commits: list[CommitInfo] = field(default_factory=list)
    summary: str = ""


@dataclass
class NotificationResult:
    success: bool
    channel: str
    message_id: str | None = None
    error: str | None = None


@dataclass
class TicketResult:
    success: bool
    ticket_key: str | None = None
    ticket_url: str | None = None
    error: str | None = None


class MetricsProvider(ABC):
    @abstractmethod
    async def query_range(
        self, query: str, start: datetime, end: datetime, step: str = "1m"
    ) -> MetricResult:
        pass

    @abstractmethod
    async def get_standard_metrics(
        self, service: str, start: datetime, end: datetime
    ) -> list[MetricResult]:
        pass


class LogsProvider(ABC):
    @abstractmethod
    async def query_logs(
        self, service: str, start: datetime, end: datetime, level: str = "error"
    ) -> LogResult:
        pass


class KubernetesProvider(ABC):
    @abstractmethod
    async def investigate(
        self, namespace: str, service: str, start: datetime, end: datetime
    ) -> KubernetesResult:
        pass


class DeploymentProvider(ABC):
    @abstractmethod
    async def get_recent_deployments(
        self, service: str, start: datetime, end: datetime
    ) -> DeploymentResult:
        pass


class GitProvider(ABC):
    @abstractmethod
    async def get_recent_changes(
        self, repo: str, start: datetime, end: datetime
    ) -> GitResult:
        pass


class NotificationProvider(ABC):
    @abstractmethod
    async def send(self, channel: str, message: str, metadata: dict | None = None) -> NotificationResult:
        pass


class TicketingProvider(ABC):
    @abstractmethod
    async def create_ticket(
        self, title: str, description: str, metadata: dict | None = None
    ) -> TicketResult:
        pass


class DocumentationProvider(ABC):
    @abstractmethod
    async def list_documents(self, path: str | None = None) -> list[dict]:
        pass

    @abstractmethod
    async def read_document(self, path: str) -> str:
        pass
