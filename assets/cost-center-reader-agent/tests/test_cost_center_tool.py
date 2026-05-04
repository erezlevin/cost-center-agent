"""Unit tests for the get_top_cost_centers tool."""
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from tools.cost_center_tool import SELECT_FIELDS, create_cost_center_tool


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

MOCK_COST_CENTERS = [
    {
        "ControllingArea": "A000",
        "CostCenter": "1000",
        "CostCenterName": "Corporate IT",
        "CostCenterDescription": "Corporate Information Technology",
        "CompanyCode": "1000",
        "CostCenterCurrency": "USD",
    },
    {
        "ControllingArea": "A000",
        "CostCenter": "1100",
        "CostCenterName": "Finance",
        "CostCenterDescription": "Finance Department",
        "CompanyCode": "1000",
        "CostCenterCurrency": "USD",
    },
    {
        "ControllingArea": "A000",
        "CostCenter": "1200",
        "CostCenterName": "Human Resources",
        "CostCenterDescription": "HR Department",
        "CompanyCode": "1000",
        "CostCenterCurrency": "USD",
    },
    {
        "ControllingArea": "A000",
        "CostCenter": "2000",
        "CostCenterName": "Manufacturing",
        "CostCenterDescription": "Manufacturing Ops",
        "CompanyCode": "1000",
        "CostCenterCurrency": "USD",
    },
    {
        "ControllingArea": "A000",
        "CostCenter": "3000",
        "CostCenterName": "Sales",
        "CostCenterDescription": "Sales Department",
        "CompanyCode": "1000",
        "CostCenterCurrency": "USD",
    },
]


def make_mock_mcp_tool(return_value):
    """Create a mock MCP tool with ainvoke returning the given value."""
    mock_tool = MagicMock()
    mock_tool.name = "list_a_costcenter"
    mock_tool.ainvoke = AsyncMock(return_value=return_value)
    return mock_tool


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_tool_passes_top_5_to_mcp(add_agent_to_path):
    """Tool must call the MCP tool with top=5."""
    mock_mcp = make_mock_mcp_tool(json.dumps({"value": MOCK_COST_CENTERS}))
    tool = create_cost_center_tool(mock_mcp)

    await tool.ainvoke({})

    mock_mcp.ainvoke.assert_called_once()
    call_kwargs = mock_mcp.ainvoke.call_args[0][0]
    assert call_kwargs["top"] == 5


@pytest.mark.asyncio
async def test_tool_passes_correct_select_fields(add_agent_to_path):
    """Tool must pass the expected select fields."""
    mock_mcp = make_mock_mcp_tool(json.dumps({"value": MOCK_COST_CENTERS}))
    tool = create_cost_center_tool(mock_mcp)

    await tool.ainvoke({})

    call_kwargs = mock_mcp.ainvoke.call_args[0][0]
    assert call_kwargs["select"] == SELECT_FIELDS


@pytest.mark.asyncio
async def test_tool_returns_formatted_list(add_agent_to_path):
    """Tool response must contain formatted cost center IDs and names."""
    mock_mcp = make_mock_mcp_tool(json.dumps({"value": MOCK_COST_CENTERS}))
    tool = create_cost_center_tool(mock_mcp)

    result = await tool.ainvoke({})

    assert "1000" in result
    assert "Corporate IT" in result
    assert "Finance" in result
    assert "Human Resources" in result
    assert "Manufacturing" in result
    assert "Sales" in result


@pytest.mark.asyncio
async def test_tool_limits_to_5_results(add_agent_to_path):
    """Tool must return at most 5 cost centers even if MCP returns more."""
    extra = MOCK_COST_CENTERS + [
        {
            "ControllingArea": "A000",
            "CostCenter": "9999",
            "CostCenterName": "Extra CC",
            "CostCenterDescription": "Should not appear",
            "CompanyCode": "1000",
            "CostCenterCurrency": "USD",
        }
    ]
    mock_mcp = make_mock_mcp_tool(json.dumps({"value": extra}))
    tool = create_cost_center_tool(mock_mcp)

    result = await tool.ainvoke({})

    # The 6th entry should not appear
    assert "9999" not in result
    assert "Extra CC" not in result


@pytest.mark.asyncio
async def test_tool_handles_empty_response(add_agent_to_path):
    """Tool must return a 'no results' message when MCP returns empty list."""
    mock_mcp = make_mock_mcp_tool(json.dumps({"value": []}))
    tool = create_cost_center_tool(mock_mcp)

    result = await tool.ainvoke({})

    assert "No cost centers found" in result


@pytest.mark.asyncio
async def test_tool_handles_mcp_error(add_agent_to_path):
    """Tool must propagate errors from the MCP call."""
    mock_mcp = MagicMock()
    mock_mcp.name = "list_a_costcenter"
    mock_mcp.ainvoke = AsyncMock(side_effect=RuntimeError("MCP connection failed"))
    tool = create_cost_center_tool(mock_mcp)

    with pytest.raises(RuntimeError, match="MCP connection failed"):
        await tool.ainvoke({})


@pytest.mark.asyncio
async def test_tool_handles_dict_response(add_agent_to_path):
    """Tool must handle dict (non-JSON-string) responses from the MCP tool."""
    mock_mcp = make_mock_mcp_tool({"value": MOCK_COST_CENTERS[:2]})
    tool = create_cost_center_tool(mock_mcp)

    result = await tool.ainvoke({})

    assert "1000" in result
    assert "1100" in result
