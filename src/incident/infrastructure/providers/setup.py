"""Configure production providers based on environment."""

import logging

from incident.config import get_settings
from incident.infrastructure.providers.filesystem_docs import FilesystemDocumentationProvider
from incident.infrastructure.providers.gcp_logging import GoogleCloudLoggingProvider
from incident.infrastructure.providers.github import GitHubProvider
from incident.infrastructure.providers.github_deployments import GitHubDeploymentProvider
from incident.infrastructure.providers.jira import JiraProvider
from incident.infrastructure.providers.kubernetes import KubernetesAPIProvider
from incident.infrastructure.providers.loki import LokiLogsProvider
from incident.infrastructure.providers.prometheus import PrometheusProvider
from incident.infrastructure.providers.registry import get_provider_registry
from incident.infrastructure.providers.slack import SlackProvider
from incident.infrastructure.providers.stubs import StubLogsProvider

logger = logging.getLogger(__name__)


def _is_strict(settings) -> bool:
    return settings.strict_integrations or settings.environment in ("production", "staging")


def _configure_logs(registry, settings) -> None:
    if settings.gcp_project_id:
        registry.register_logs(
            GoogleCloudLoggingProvider(
                project_id=settings.gcp_project_id,
                credentials_path=settings.google_application_credentials or None,
            )
        )
        logger.info("Registered Google Cloud Logging provider")
    elif settings.loki_url:
        registry.register_logs(LokiLogsProvider())
        logger.info("Registered Loki logs provider")
    elif _is_strict(settings):
        logger.error("No logs provider configured (set GCP_PROJECT_ID or LOKI_URL)")
    else:
        registry.register_logs(StubLogsProvider())


def configure_providers() -> None:
    settings = get_settings()
    registry = get_provider_registry()

    registry.register_metrics(PrometheusProvider(settings.prometheus_url))
    registry.register_kubernetes(KubernetesAPIProvider(settings.kubeconfig or None))
    registry.register_git(GitHubProvider(settings.github_token, settings.github_repo))

    if settings.github_token and settings.github_repo:
        registry.register_deployment(GitHubDeploymentProvider())
        logger.info("Registered GitHub deployment provider")
    elif _is_strict(settings):
        logger.error("GitHub deployment provider not configured (GITHUB_TOKEN + GITHUB_REPO)")

    _configure_logs(registry, settings)

    registry.register_notification(SlackProvider(settings.slack_bot_token, settings.slack_channel))
    registry.register_ticketing(
        JiraProvider(settings.jira_url, settings.jira_api_token, settings.jira_project_key)
    )
    registry.register_documentation(FilesystemDocumentationProvider(settings.docs_path))
