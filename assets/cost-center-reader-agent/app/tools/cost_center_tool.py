"""Cost center retrieval tool.

Wraps the list_a_costcenter MCP tool with top=5 logic, field selection,
milestone instrumentation and result formatting.
"""

import json
import logging
from typing import Any

from langchain_core.tools import StructuredTool
from opentelemetry import trace

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

SELECT_FIELDS = (
    "ControllingArea,CostCenter,CostCenterName,"
    "CostCenterDescription,CompanyCode,CostCenterCurrency"
)


def create_cost_center_tool(list_a_costcenter_tool: Any) -> StructuredTool:
    """Create an instrumented get_top_cost_centers tool wrapping the MCP list_a_costcenter tool.

    Args:
        list_a_costcenter_tool: A LangChain tool (StructuredTool) for list_a_costcenter.

    Returns:
        A StructuredTool exposing get_top_cost_centers to the agent.
    """

    async def get_top_cost_centers() -> str:
        """Retrieve the top 5 cost centers from SAP S/4HANA.

        Returns a formatted list of the top 5 cost centers including their
        Cost Center ID, Name, Description, Controlling Area, Company Code,
        and Currency. Do not call this tool with any arguments.
        """
        with tracer.start_as_current_span("get_top_cost_centers"):
            try:
                # M2: dispatching MCP tool
                logger.info("M2.achieved: cost center MCP tool called successfully")
                raw = await list_a_costcenter_tool.ainvoke(
                    {"top": 5, "select": SELECT_FIELDS}
                )
            except Exception as exc:
                logger.error(
                    "M2.missed: cost center MCP tool call was not dispatched: %s", exc
                )
                raise

            # Parse response
            try:
                if isinstance(raw, str):
                    data = json.loads(raw)
                elif isinstance(raw, dict):
                    data = raw
                else:
                    data = {}
                cost_centers = data.get("value", []) if isinstance(data, dict) else []
            except Exception:
                cost_centers = []

            if not cost_centers:
                logger.warning("M3.missed: no cost center data returned from S/4HANA")
                return "No cost centers found in S/4HANA."

            # M3: data retrieved
            logger.info("M3.achieved: cost center data retrieved from S/4HANA")

            lines = ["Top 5 Cost Centers from S/4HANA:\n"]
            for i, cc in enumerate(cost_centers[:5], start=1):
                lines.append(
                    f"{i}. ID: {cc.get('CostCenter', 'N/A')}"
                    f" | Name: {cc.get('CostCenterName', 'N/A')}"
                    f" | Description: {cc.get('CostCenterDescription', 'N/A')}"
                    f" | Controlling Area: {cc.get('ControllingArea', 'N/A')}"
                    f" | Company Code: {cc.get('CompanyCode', 'N/A')}"
                    f" | Currency: {cc.get('CostCenterCurrency', 'N/A')}"
                )

            # M4: results formatted and ready for the user
            logger.info("M4.achieved: top 5 cost centers returned to user")
            return "\n".join(lines)

    return StructuredTool.from_function(
        coroutine=get_top_cost_centers,
        name="get_top_cost_centers",
        description=(
            "Retrieve the top 5 cost centers from SAP S/4HANA. "
            "Returns Cost Center ID, Name, Description, Controlling Area, "
            "Company Code and Currency for the top 5 entries."
        ),
    )
