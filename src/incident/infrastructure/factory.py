"""Factory for LLM and embedding providers."""

from incident.config import get_settings
from incident.infrastructure.embeddings.base import EmbeddingProvider
from incident.infrastructure.llm.base import LLMProvider


class ConfigurationError(RuntimeError):
    pass


def create_llm_provider() -> LLMProvider:
    settings = get_settings()
    if not settings.openai_api_key or settings.openai_api_key in ("", "sk-..."):
        if settings.environment in ("production", "staging"):
            raise ConfigurationError(
                "OPENAI_API_KEY is required in production. Set a valid API key."
            )
        from incident.infrastructure.llm.mock_provider import MockLLMProvider
        return MockLLMProvider()

    from incident.infrastructure.llm.openai_provider import OpenAILLMProvider
    return OpenAILLMProvider()


def create_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if not settings.openai_api_key or settings.openai_api_key in ("", "sk-..."):
        if settings.environment in ("production", "staging"):
            raise ConfigurationError(
                "OPENAI_API_KEY is required in production for embeddings."
            )
        from incident.infrastructure.embeddings.mock_embeddings import MockEmbeddingProvider
        return MockEmbeddingProvider()

    from incident.infrastructure.embeddings.openai_embeddings import OpenAIEmbeddingProvider
    return OpenAIEmbeddingProvider()
