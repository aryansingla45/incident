from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Incident Response Platform"
    environment: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://incident:incident@localhost:5432/incident"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 1536

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    prometheus_url: str = "http://localhost:9090"
    kubeconfig: str = ""
    github_token: str = ""
    github_repo: str = ""
    slack_bot_token: str = ""
    slack_channel: str = "#incidents"
    jira_url: str = ""
    jira_api_token: str = ""
    jira_project_key: str = "INC"
    docs_path: str = "/data/docs"

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    rate_limit: str = "100/minute"


@lru_cache
def get_settings() -> Settings:
    return Settings()
