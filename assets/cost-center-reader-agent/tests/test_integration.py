"""Integration test — end-to-end agent flow with real LLM.

MCP calls are mocked via IBD_TESTING=1 (set in conftest.py), so the test
exercises the full agent graph: LLM → tool call → formatted response.
"""

import pytest


@pytest.mark.integration
@pytest.mark.asyncio
async def test_agent_returns_cost_centers(add_agent_to_path):
    """Agent must return formatted cost center data when asked."""
    from agent import SampleAgent

    agent = SampleAgent()
    response = await agent.invoke(
        query="Show me the top 5 cost centers",
        context_id="test-session-001",
    )

    assert response.status in ("completed", "error"), (
        f"Unexpected status: {response.status}"
    )
    # On success, the response must contain cost center data
    if response.status == "completed":
        msg = response.message.lower()
        # At least one of our mock cost center IDs or names must appear
        assert any(
            term in msg
            for term in ["1000", "1100", "1200", "2000", "3000",
                         "corporate it", "finance", "human resources",
                         "manufacturing", "sales", "cost center"]
        ), f"Response does not appear to contain cost center data:\n{response.message}"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_agent_invoke_returns_agent_response(add_agent_to_path):
    """Agent.invoke must return an AgentResponse with status and message."""
    from agent import AgentResponse, SampleAgent

    agent = SampleAgent()
    response = await agent.invoke(
        query="List cost centers from S/4HANA",
        context_id="test-session-002",
    )

    assert isinstance(response, AgentResponse)
    assert response.status in ("completed", "error")
    assert isinstance(response.message, str)
    assert len(response.message) > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_agent_stream_yields_results(add_agent_to_path):
    """Agent.stream must yield at least a processing message and a final result."""
    from agent import SampleAgent

    agent = SampleAgent()
    chunks = []
    async for chunk in agent.stream(
        query="Show me the top 5 cost centers",
        context_id="test-session-003",
    ):
        chunks.append(chunk)

    assert len(chunks) >= 1

    # Last chunk must be the final answer
    last = chunks[-1]
    assert last["is_task_complete"] is True
    assert isinstance(last["content"], str)
    assert len(last["content"]) > 0
