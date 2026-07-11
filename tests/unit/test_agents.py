import pytest

from incident.agents import metrics_agent, root_cause_agent
from incident.agents.base import AgentDeps
from incident.graph.state import InvestigationState
from incident.infrastructure.embeddings.mock_embeddings import MockEmbeddingProvider
from incident.infrastructure.llm.mock_provider import MockLLMProvider
from incident.infrastructure.providers.registry import ProviderRegistry


@pytest.mark.asyncio
async def test_metrics_agent():
    state: InvestigationState = {
        "alert": {"service": "api", "title": "High error rate"},
    }
    deps = AgentDeps(providers=ProviderRegistry(), llm=MockLLMProvider())
    output = await metrics_agent.run(state, deps)
    assert output.agent_name == "metrics_agent"
    assert output.success


@pytest.mark.asyncio
async def test_root_cause_agent():
    state: InvestigationState = {
        "alert": {"title": "API Error Rate > 12%"},
        "agent_outputs": {
            "metrics_agent": {"summary": "Error rate at 15%"},
            "log_agent": {"summary": "NullPointerException in handler"},
        },
    }
    deps = AgentDeps(providers=ProviderRegistry(), llm=MockLLMProvider())
    output = await root_cause_agent.run(state, deps)
    assert output.agent_name == "root_cause_agent"
    assert output.success
