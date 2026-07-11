import uuid

import pytest

from incident.agents.base import AgentDeps
from incident.graph.investigation_graph import run_investigation
from incident.graph.state import InvestigationState
from incident.infrastructure.embeddings.mock_embeddings import MockEmbeddingProvider
from incident.infrastructure.llm.mock_provider import MockLLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry


@pytest.mark.asyncio
async def test_investigation_graph():
    state: InvestigationState = {
        "incident_id": str(uuid.uuid4()),
        "workflow_id": str(uuid.uuid4()),
        "alert": {"title": "API Error Rate > 12%", "service": "api"},
        "context": {},
        "agent_outputs": {},
        "errors": [],
    }
    deps = AgentDeps(
        providers=ProviderRegistry(),
        llm=MockLLMProvider(),
        embedder=MockEmbeddingProvider(),
    )
    result = await run_investigation(state, deps)
    assert "agent_outputs" in result
    assert "metrics_agent" in result["agent_outputs"]
    assert result.get("awaiting_feedback") is True
