"""Integration test: full agent evaluation flow with mocked LLM and MCP tools."""
import asyncio
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from langchain_core.messages import AIMessage


@pytest.fixture
def mock_tools():
    """Return a minimal list of mock tools for the agent."""
    tool1 = MagicMock()
    tool1.name = "get_salesorder_for_sap_self"
    tool1.description = "Get sales order"
    tool2 = MagicMock()
    tool2.name = "list_salesorderitem_for_sap_self"
    tool2.description = "List sales order items"
    return [tool1, tool2]


@pytest.fixture
def mock_llm_response():
    """Mock LLM response simulating agent completing a risk evaluation."""
    response_msg = AIMessage(
        content=(
            "Risk evaluation for Sales Order 1000001:\n\n"
            "| Line | Material | Qty | Delivery Date | Classification |\n"
            "|------|----------|-----|---------------|----------------|\n"
            "| 10 | MAT-00100 | 50 | 2026-01-15 | No Risk |\n"
            "| 20 | MAT-00200 | 100 | 2026-01-15 | Top Urgent |\n\n"
            "URGENT — Unfulfillable Lines Detected.\n"
            "Line 20 (MAT-00200) requires 100 units but only 30 are available "
            "and no inbound shipment covers the shortfall.\n\n"
            "Please review the escalation email to the Procurement Team. "
            "Reply 'confirm' to send or 'cancel' to abort."
        )
    )
    return response_msg


@pytest.mark.asyncio
async def test_agent_invoke_returns_risk_evaluation(mock_tools, mock_llm_response):
    """Agent invoke() should complete and return a risk evaluation response."""
    from app.agent import SampleAgent

    agent = SampleAgent()

    with patch.object(agent, "_run_evaluation", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = {"messages": [mock_llm_response]}

        result = await agent.invoke(
            query="Evaluate delivery risk for sales order 1000001",
            context_id="test-context-001",
            tools=mock_tools,
        )

    assert result.status == "completed"
    assert "1000001" in result.message or "Risk" in result.message


@pytest.mark.asyncio
async def test_agent_stream_yields_processing_then_result(mock_tools, mock_llm_response):
    """Agent stream() should yield a processing update then a completed result."""
    from app.agent import SampleAgent

    agent = SampleAgent()

    with patch.object(agent, "_run_evaluation", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = {"messages": [mock_llm_response]}

        chunks = []
        async for chunk in agent.stream(
            query="Evaluate delivery risk for sales order 1000001",
            context_id="test-context-002",
            tools=mock_tools,
        ):
            chunks.append(chunk)

    assert len(chunks) >= 2
    # First chunk: processing
    assert chunks[0]["is_task_complete"] is False
    # Last chunk: completed
    assert chunks[-1]["is_task_complete"] is True
    assert chunks[-1]["content"] is not None


@pytest.mark.asyncio
async def test_agent_handles_no_tools():
    """Agent should handle the case where no tools are available gracefully."""
    from app.agent import SampleAgent

    agent = SampleAgent()
    no_tool_response = AIMessage(content="Tools are temporarily unavailable.")

    with patch.object(agent, "_run_evaluation", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = {"messages": [no_tool_response]}

        result = await agent.invoke(
            query="Evaluate sales order 1000001",
            context_id="test-context-003",
            tools=[],
        )

    assert result.status == "completed"
    assert result.message is not None
