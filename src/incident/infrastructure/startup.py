"""Validate production configuration at startup."""

import logging

from incident.config import get_settings

logger = logging.getLogger(__name__)

INSECURE_JWT_SECRETS = {
    "change-me-in-production",
    "changeme",
    "secret",
}


def validate_production_settings() -> None:
    settings = get_settings()
    if settings.environment not in ("production", "staging"):
        return

    errors: list[str] = []

    if not settings.openai_api_key or settings.openai_api_key == "sk-...":
        errors.append("OPENAI_API_KEY must be set")

    if settings.jwt_secret in INSECURE_JWT_SECRETS or len(settings.jwt_secret) < 32:
        errors.append("JWT_SECRET must be at least 32 characters and not a default value")

    if settings.cors_origins == ["*"]:
        errors.append("CORS_ORIGINS must be restricted in production (not ['*'])")

    if settings.strict_integrations or settings.environment in ("production", "staging"):
        if not settings.gcp_project_id and not settings.loki_url:
            errors.append("Configure GCP_PROJECT_ID or LOKI_URL for production log ingestion")
        if not settings.github_token or not settings.github_repo:
            errors.append("Configure GITHUB_TOKEN and GITHUB_REPO for deployment history")

    if errors:
        raise RuntimeError("Production configuration invalid: " + "; ".join(errors))

    logger.info("Production configuration validated")
