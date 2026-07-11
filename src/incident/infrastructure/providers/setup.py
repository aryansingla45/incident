"""Configure production providers based on environment."""

from incident.config import get_settings
from incident.infrastructure.providers.filesystem_docs import FilesystemDocumentationProvider
from incident.infrastructure.providers.github import GitHubProvider
from incident.infrastructure.providers.jira import JiraProvider
from incident.infrastructure.providers.kubernetes import KubernetesAPIProvider
from incident.infrastructure.providers.prometheus import PrometheusProvider
from incident.infrastructure.providers.registry import get_provider_registry
from incident.infrastructure.providers.slack import SlackProvider


def configure_providers() -> None:
    settings = get_settings()
    registry = get_provider_registry()

    registry.register_metrics(PrometheusProvider(settings.prometheus_url))
    registry.register_kubernetes(KubernetesAPIProvider(settings.kubeconfig or None))
    registry.register_git(GitHubProvider(settings.github_token, settings.github_repo))
    registry.register_notification(SlackProvider(settings.slack_bot_token, settings.slack_channel))
    registry.register_ticketing(
        JiraProvider(settings.jira_url, settings.jira_api_token, settings.jira_project_key)
    )
    registry.register_documentation(FilesystemDocumentationProvider(settings.docs_path))
