# ADR-008: Mock LLM/Embedder Fallback

**Status:** Accepted  
**Date:** 2026-07-11

## Context

Developers and CI must run the platform without OpenAI API keys. LLM responses must be deterministic in tests.

## Decision

`get_llm()` and `get_embedder()` in `api/deps.py`:

- If `OPENAI_API_KEY` is set and not placeholder `sk-...` → use OpenAI providers
- Otherwise → `MockLLMProvider` and `MockEmbeddingProvider`

Mock LLM returns structured JSON for root cause and resolution prompts. Mock embeddings use SHA-256–derived deterministic vectors.

## Consequences

**Positive:**
- Zero-config local development
- Deterministic unit and graph tests

**Negative:**
- Mock responses may not reflect production LLM quality
- Celery worker does not yet use same selection logic

## References

- `src/incident/infrastructure/llm/mock_provider.py`
- `src/incident/infrastructure/embeddings/mock_embeddings.py`
- `src/incident/api/deps.py`
