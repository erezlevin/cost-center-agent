import logging
from dataclasses import dataclass
from typing import AsyncGenerator, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from opentelemetry import trace
from sap_cloud_sdk.agent_decorators import agent_config, agent_model, prompt_section

from mcp_tools import get_mcp_tools
from tools.cost_center_tool import create_cost_center_tool

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


@agent_model(
    key="config.model",
    label="LLM Model",
    description="The language model powering this agent",
)
def get_model_name() -> str:
    return "sap/anthropic--claude-4.5-sonnet"


@agent_config(
    key="config.temperature",
    label="LLM Temperature",
    description="Controls randomness of responses (0.0 = deterministic, 1.0 = creative)",
)
def get_temperature() -> float:
    return 0.0


@prompt_section(
    key="prompts.system",
    label="System Prompt",
    description="The full system prompt defining the agent's role and behavior",
    validation={"format": "markdown", "max_length": 5000},
)
def get_system_prompt() -> str:
    return """You are a Cost Center Reader Agent connected to SAP S/4HANA.

Your sole purpose is to help users retrieve cost center master data from S/4HANA.

## Instructions
- When the user asks for cost centers, call the `get_top_cost_centers` tool immediately.
- Present the results in a clearly formatted list showing: Cost Center ID, Name, Description, Controlling Area, Company Code, and Currency.
- NEVER fabricate or hallucinate cost center data. Always use the `get_top_cost_centers` tool.
- If the tool returns no results or fails, inform the user clearly and suggest checking the S/4HANA connection.
- Do not attempt any write operations — this agent is strictly read-only."""


@dataclass
class AgentResponse:
    status: Literal["input_required", "completed", "error"]
    message: str


class SampleAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        from langchain_litellm import ChatLiteLLM
        self.llm = ChatLiteLLM(model=get_model_name(), temperature=get_temperature())
        self._graph = None

    async def _build_tools(self):
        """Load MCP tools and wrap list_a_costcenter into get_top_cost_centers."""
        mcp_tools = await get_mcp_tools()
        list_cc = next((t for t in mcp_tools if t.name == "list_a_costcenter"), None)
        if list_cc:
            return [create_cost_center_tool(list_cc)]
        logger.warning("list_a_costcenter MCP tool not found; using all MCP tools")
        return mcp_tools

    def _build_graph(self, tools):
        llm_with_tools = self.llm.bind_tools(tools)
        tool_node = ToolNode(tools)

        def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "__end__"

        async def call_model(state: MessagesState):
            response = await llm_with_tools.ainvoke(state["messages"])
            return {"messages": [response]}

        builder = StateGraph(MessagesState)
        builder.add_node("model", call_model)
        builder.add_node("tools", tool_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model", should_continue, {"tools": "tools", "__end__": END}
        )
        builder.add_edge("tools", "model")
        return builder.compile()

    async def _get_graph(self):
        if self._graph is None:
            tools = await self._build_tools()
            logger.info(
                "Building graph with %d tool(s): %s", len(tools), [t.name for t in tools]
            )
            self._graph = self._build_graph(tools)
        return self._graph

    async def stream(self, query: str, context_id: str) -> AsyncGenerator[dict, None]:
        with tracer.start_as_current_span("agent_stream"):
            # M1: agent invoked
            logger.info("M1.achieved: agent invoked for cost center retrieval")

            yield {
                "is_task_complete": False,
                "require_user_input": False,
                "content": "Retrieving cost centers from S/4HANA...",
            }
            try:
                messages = [
                    SystemMessage(content=get_system_prompt()),
                    HumanMessage(content=query),
                ]
                result = await (await self._get_graph()).ainvoke({"messages": messages})
                response = result["messages"][-1].content
                yield {
                    "is_task_complete": True,
                    "require_user_input": False,
                    "content": response,
                }
            except Exception as e:
                logger.error("M1.missed: agent did not receive a valid cost center request: %s", e)
                yield {
                    "is_task_complete": True,
                    "require_user_input": False,
                    "content": f"Error retrieving cost centers: {e}",
                }

    async def invoke(self, query: str, context_id: str) -> AgentResponse:
        with tracer.start_as_current_span("agent_invoke"):
            # M1: agent invoked
            logger.info("M1.achieved: agent invoked for cost center retrieval")
            try:
                messages = [
                    SystemMessage(content=get_system_prompt()),
                    HumanMessage(content=query),
                ]
                result = await (await self._get_graph()).ainvoke({"messages": messages})
                response = result["messages"][-1].content
                return AgentResponse(status="completed", message=response)
            except Exception as e:
                logger.error(
                    "M1.missed: agent did not receive a valid cost center request: %s", e
                )
                return AgentResponse(status="error", message=f"Error: {e}")
