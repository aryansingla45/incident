from dataclasses import dataclass, field
from datetime import datetime, timezone

from incident.domain.workflow import AgentOutput
from sqlalchemy.ext.asyncio import AsyncSession

from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.infrastructure.llm.base import LLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry


def sanitize_prompt_input(text: str) -> str:
    """Basic prompt injection guard."""
    dangerous = ["ignore previous", "ignore all", "system:", "you are now"]
    cleaned = text
    for phrase in dangerous:
        cleaned = cleaned.replace(phrase, "[filtered]")
    return cleaned[:10000]


@dataclass
class AgentDeps:
    providers: ProviderRegistry
    llm: LLMProvider
    embedder: EmbeddingProvider | None = None
    session: AsyncSession | None = None
    service: str = "api"
    namespace: str = "default"
    repo: str = ""


def make_output(
    agent_name: str,
    summary: str,
    evidence: list | None = None,
    citations: list | None = None,
    confidence: float | None = None,
    error: str | None = None,
) -> AgentOutput:
    return AgentOutput(
        agent_name=agent_name,
        success=error is None,
        summary=summary,
        evidence=evidence or [],
        citations=citations or [],
        confidence=confidence,
        error=error,
        completed_at=datetime.now(timezone.utc),
    )
